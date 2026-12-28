"""Agent-controlled execution graphs.

The host agent defines nodes, tools, parameters and dependencies. The
orchestrator executes exactly that graph — it never invents objectives,
selects conclusions, or overrides scientific judgment.
"""
from __future__ import annotations

import copy
import hashlib
import json
import os
import threading
import time
import uuid
from concurrent.futures import ThreadPoolExecutor

from .errors import ValidationError, NotFoundError


class ExecutionGraph:
    def __init__(self, graph_id=None, name=""):
        self.id = graph_id or uuid.uuid4().hex
        self.name = name
        self.nodes = {}   # id -> {tool, params, depends_on, condition, repeat}
        self.results = {}  # id -> invoke envelope or error dict
        self.status = "created"  # created|running|paused|completed|failed|cancelled
        self.created_at = time.time()
        self._cancel = threading.Event()

    def add_node(self, node_id, tool, params=None, depends_on=None,
                 condition=None, repeat=1):
        if not isinstance(node_id, str) or not node_id or node_id.startswith("_"):
            raise ValidationError("node id must be a non-empty string not starting with '_'")
        if not isinstance(tool, str) or not tool:
            raise ValidationError("tool must be a non-empty string")
        if params is not None and not isinstance(params, dict):
            raise ValidationError("node params must be an object")
        if depends_on is not None and (not isinstance(depends_on, list)
                or not all(isinstance(d, str) for d in depends_on)):
            raise ValidationError("depends_on must be an array of node ids")
        if condition is not None and not isinstance(condition, dict):
            raise ValidationError("condition must be an object")
        if node_id in self.nodes:
            raise ValidationError(f"duplicate node {node_id}")
        if isinstance(repeat, bool) or not isinstance(repeat, int) \
                or repeat < 1 or repeat > 1000:
            raise ValidationError("repeat must be in [1, 1000] (bounded iteration)")
        self.nodes[node_id] = {
            "id": node_id, "tool": tool, "params": params or {},
            "depends_on": depends_on or [], "condition": condition,
            "repeat": repeat}
        return self.nodes[node_id]

    def remove_node(self, node_id):
        if node_id not in self.nodes:
            raise NotFoundError(f"node {node_id} not found")
        del self.nodes[node_id]
        for n in self.nodes.values():
            n["depends_on"] = [d for d in n["depends_on"] if d != node_id]
        self.results.pop(node_id, None)

    def update_node(self, node_id, **changes):
        if node_id not in self.nodes:
            raise NotFoundError(f"node {node_id} not found")
        if self.status == "running":
            raise ValidationError("cannot modify a running graph; cancel first")
        node = dict(self.nodes[node_id])
        for k in ("tool", "params", "depends_on", "condition", "repeat"):
            if k in changes:
                node[k] = changes[k]
        # Re-validate through add_node rules on a scratch graph shape.
        probe = ExecutionGraph()
        probe.add_node(node_id, node["tool"], node.get("params"),
                       node.get("depends_on"), node.get("condition"),
                       node.get("repeat", 1))
        self.nodes[node_id] = probe.nodes[node_id]
        # Editing a node invalidates its (and dependents') stale results.
        stale = {node_id}
        changed = True
        while changed:
            changed = False
            for nid, n in self.nodes.items():
                if nid not in stale and any(d in stale for d in n["depends_on"]):
                    stale.add(nid); changed = True
        for nid in stale:
            self.results.pop(nid, None)
        if self.status in ("completed", "failed", "cancelled"):
            self.status = "paused"
        return self.nodes[node_id]

    def _validate(self):
        for n in self.nodes.values():
            for dep in n["depends_on"]:
                if dep not in self.nodes:
                    raise ValidationError(f"node {n['id']} depends on unknown {dep}")
        # cycle detection (DFS)
        state = {}
        def visit(node, stack):
            state[node] = 1
            for dep in self.nodes[node]["depends_on"]:
                if state.get(dep) == 1:
                    raise ValidationError(f"dependency cycle via {dep}")
                if state.get(dep, 0) == 0:
                    visit(dep, stack)
            state[node] = 2
        for node in self.nodes:
            if state.get(node, 0) == 0:
                visit(node, [])

    def _condition_met(self, node):
        cond = node.get("condition")
        if not cond:
            return True
        # {"node": id, "path": "result.value", "op": ">", "value": 0}
        src = self.results.get(cond["node"])
        if not src or "result" not in src:
            return False
        value = src
        for part in cond.get("path", "result").split("."):
            if isinstance(value, dict) and part in value:
                value = value[part]
            else:
                return False
        op, target = cond.get("op", "=="), cond.get("value")
        try:
            return {"==": value == target, "!=": value != target,
                    ">": value > target, "<": value < target,
                    ">=": value >= target, "<=": value <= target,
                    "truthy": bool(value)}[op]
        except TypeError:
            return False

    def _resolve_params(self, params):
        """Allow {"$from": "node_id", "path": "result.x"} references."""
        if isinstance(params, dict):
            if "$from" in params:
                src = self.results.get(params["$from"])
                if not src:
                    raise ValidationError(f"missing result from {params['$from']}")
                value = src
                for part in str(params.get("path", "result")).split("."):
                    if not isinstance(value, dict) or part not in value:
                        raise ValidationError(
                            f"$from path {params.get('path')!r} not present "
                            f"in result of {params['$from']}")
                    value = value[part]
                return copy.deepcopy(value)
            return {k: self._resolve_params(v) for k, v in params.items()}
        if isinstance(params, list):
            return [self._resolve_params(v) for v in params]
        return params

    def execute(self, lab, ctx=None, parallel=True, max_workers=4,
                checkpoint_path=None):
        if not 1 <= int(max_workers) <= 32:
            raise ValidationError("max_workers must be in [1, 32] "
                                  "(resource budget bound)")
        if len(self.nodes) > 10000:
            raise ValidationError("graph exceeds 10000-node bound")
        self._validate()
        self.status = "running"
        self._cancel.clear()
        pending = {nid for nid in self.nodes if nid not in self.results}
        try:
            while pending:
                if self._cancel.is_set():
                    self.status = "cancelled"
                    return self.report()
                ready = [nid for nid in pending
                         if all(d in self.results for d in
                                self.nodes[nid]["depends_on"])]
                if not ready:
                    raise ValidationError("no runnable nodes (dependency deadlock)")
                def run(nid):
                    node = self.nodes[nid]
                    if not self._condition_met(node):
                        return nid, {"skipped": True,
                                     "reason": "condition not met"}
                    params = self._resolve_params(node["params"])
                    runs = []
                    for _ in range(node["repeat"]):
                        runs.append(lab.invoke(node["tool"], params, ctx=ctx))
                    return nid, runs[0] if len(runs) == 1 else {
                        "runs": runs, "repeat": len(runs),
                        "result": runs[-1]["result"]}
                if parallel and len(ready) > 1:
                    from concurrent.futures import as_completed
                    errors = []
                    with ThreadPoolExecutor(max_workers=max_workers) as pool:
                        futures = {pool.submit(run, nid): nid for nid in ready}
                        for fut in as_completed(futures):
                            try:
                                nid, res = fut.result()
                                self.results[nid] = res
                                pending.discard(nid)
                            except Exception as e:  # keep sibling successes
                                errors.append(e)
                    if checkpoint_path:
                        self.checkpoint(checkpoint_path)
                    if errors:
                        raise errors[0]
                else:
                    for nid in ready:
                        _, res = run(nid)
                        self.results[nid] = res
                        pending.discard(nid)
                        if checkpoint_path:
                            # Long-horizon: durable after every node, so a
                            # crash resumes instead of restarting.
                            self.checkpoint(checkpoint_path)
            self.results.pop("_error", None)
            self.status = "completed"
        except Exception as e:
            self.status = "failed"
            self.results["_error"] = {"error": str(e),
                                      "type": type(e).__name__}
            raise
        return self.report()

    def cancel(self):
        self._cancel.set()
        if self.status == "running":
            self.status = "cancelled"
        return {"graph_id": self.id, "status": self.status}

    def checkpoint(self, path):
        data = {"format": "sia-execution-checkpoint/1.0",
                "id": self.id, "name": self.name, "nodes": self.nodes,
                "results": self.results, "status": self.status,
                "created_at": self.created_at, "checkpoint_at": time.time()}
        data["sha256"] = hashlib.sha256(json.dumps(
            {k: data[k] for k in ("id", "nodes", "results")},
            sort_keys=True, default=str).encode()).hexdigest()
        tmp = str(path) + ".tmp-" + uuid.uuid4().hex[:8]
        parent = os.path.dirname(os.path.abspath(path))
        os.makedirs(parent, exist_ok=True)
        with open(tmp, "w") as fh:
            json.dump(data, fh, indent=2, default=str)
            fh.flush(); os.fsync(fh.fileno())
        os.replace(tmp, path)  # atomic: crash-safe checkpoint
        return {"path": os.path.abspath(path), "nodes": len(self.nodes),
                "completed_nodes": len(
                    [n for n in self.results if not n.startswith("_")]),
                "sha256": data["sha256"]}

    @classmethod
    def resume(cls, path):
        with open(path) as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or not isinstance(
                data.get("nodes"), dict) or not isinstance(
                data.get("results", {}), dict) or "id" not in data:
            raise ValidationError("checkpoint file is malformed")
        if data.get("sha256"):
            digest = hashlib.sha256(json.dumps(
                {k: data.get(k) for k in ("id", "nodes", "results")},
                sort_keys=True, default=str).encode()).hexdigest()
            if digest != data["sha256"]:
                raise ValidationError(
                    "checkpoint hash mismatch: checkpoint was modified")
        g = cls(data["id"], data.get("name", ""))
        # Rebuild through add_node so a tampered/legacy checkpoint gets
        # the same structural validation as a fresh graph.
        for nid, node in data["nodes"].items():
            if not isinstance(node, dict) or "tool" not in node:
                raise ValidationError(f"checkpoint node {nid} is malformed")
            g.add_node(nid, node["tool"], node.get("params"),
                       node.get("depends_on"), node.get("condition"),
                       node.get("repeat", 1))
        g.results = data.get("results", {})
        unknown = [n for n in g.results
                   if not n.startswith("_") and n not in g.nodes]
        if unknown:
            raise ValidationError(
                f"checkpoint results for unknown nodes: {unknown}")
        g._validate()
        g.status = "paused"; g.created_at = data.get("created_at", time.time())
        return g

    def branch(self, name=None, keep_results=True):
        """Fork this graph: new id, deep-copied nodes; results kept
        (resume-from-here divergence) or dropped (clean rerun)."""
        fork = ExecutionGraph(name=name or (self.name + " (branch)"))
        for nid, node in self.nodes.items():
            fork.add_node(nid, node["tool"], copy.deepcopy(node.get("params")),
                          list(node.get("depends_on") or []),
                          copy.deepcopy(node.get("condition")),
                          node.get("repeat", 1))
        if keep_results:
            fork.results = copy.deepcopy(
                {k: v for k, v in self.results.items()
                 if not k.startswith("_")})
            fork.status = "paused"
        return fork

    def report(self):
        return {"graph_id": self.id, "name": self.name, "status": self.status,
                "nodes": list(self.nodes.values()),
                "results": self.results,
                "completed": [n for n in self.results if not n.startswith("_")]}
