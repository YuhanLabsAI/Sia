"""Agent-controlled execution graphs.

The host agent defines nodes, tools, parameters and dependencies. The
orchestrator executes exactly that graph — it never invents objectives,
selects conclusions, or overrides scientific judgment.
"""
from __future__ import annotations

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
        if node_id in self.nodes:
            raise ValidationError(f"duplicate node {node_id}")
        if repeat < 1 or repeat > 1000:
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
        for k in ("tool", "params", "depends_on", "condition", "repeat"):
            if k in changes:
                self.nodes[node_id][k] = changes[k]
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
                for part in params.get("path", "result").split("."):
                    value = value[part]
                return value
            return {k: self._resolve_params(v) for k, v in params.items()}
        if isinstance(params, list):
            return [self._resolve_params(v) for v in params]
        return params

    def execute(self, lab, ctx=None, parallel=True, max_workers=4):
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
                    with ThreadPoolExecutor(max_workers=max_workers) as pool:
                        for nid, res in pool.map(run, ready):
                            self.results[nid] = res
                            pending.discard(nid)
                else:
                    for nid in ready:
                        _, res = run(nid)
                        self.results[nid] = res
                        pending.discard(nid)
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
        data = {"id": self.id, "name": self.name, "nodes": self.nodes,
                "results": self.results, "status": self.status,
                "created_at": self.created_at, "checkpoint_at": time.time()}
        tmp = str(path) + ".tmp"
        with open(tmp, "w") as fh:
            json.dump(data, fh, indent=2, default=str)
        os.replace(tmp, path)  # atomic: crash-safe checkpoint
        return {"path": os.path.abspath(path), "nodes": len(self.nodes),
                "completed_nodes": len(self.results)}

    @classmethod
    def resume(cls, path):
        with open(path) as fh:
            data = json.load(fh)
        if not isinstance(data, dict) or not isinstance(
                data.get("nodes"), dict) or not isinstance(
                data.get("results", {}), dict):
            raise ValidationError("checkpoint file is malformed")
        g = cls(data["id"], data.get("name", ""))
        g.nodes = data["nodes"]; g.results = data["results"]
        g.status = "paused"; g.created_at = data.get("created_at", time.time())
        return g

    def report(self):
        return {"graph_id": self.id, "name": self.name, "status": self.status,
                "nodes": list(self.nodes.values()),
                "results": self.results,
                "completed": [n for n in self.results if not n.startswith("_")]}
