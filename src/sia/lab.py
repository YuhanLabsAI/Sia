"""SiaLab: the Python SDK entry point.

    from sia import SiaLab
    lab = SiaLab()
    lab.invoke("sia.numeric.integrate",
               {"expression": "sin(x)", "a": 0, "b": 3.141592653589793})

The host agent is the scientist. SiaLab only exposes instruments.
"""
from __future__ import annotations

import hashlib
import json
import os
import time

from .catalog import build_registry
from .compute import backends
from .errors import ValidationError, NotFoundError
from .orchestrator import ExecutionGraph
from .registry import Context, ToolSpec
from .research import KnowledgeStore
from .workspace import Workspace

__version__ = "0.2.0"
PROTOCOL_VERSION = "1.0"


class SiaLab:
    def __init__(self, network_allowed=False, root=None):
        self.registry = build_registry()
        self.knowledge = KnowledgeStore()
        self.workspace = None
        self.graphs = {}
        self.executions = {}
        self.network_allowed = network_allowed
        self.root = root or os.getcwd()
        self.version = __version__

    # ----- context / invocation -----
    def context(self, network_allowed=None, permissions=None):
        net = self.network_allowed if network_allowed is None else network_allowed
        return Context(lab=self, network_allowed=net,
                       permissions=permissions, workspace=self.workspace)

    def invoke(self, tool_id, params=None, ctx=None, network_allowed=None):
        ctx = ctx or self.context(network_allowed=network_allowed)
        if ctx.lab is None:
            ctx.lab = self
        envelope = self.registry.invoke(tool_id, params or {}, ctx)
        params_hash = hashlib.sha256(json.dumps(
            params or {}, sort_keys=True, default=str).encode()).hexdigest()
        result_hash = hashlib.sha256(json.dumps(
            envelope["result"], sort_keys=True, default=str).encode()).hexdigest()
        envelope["provenance"] = {
            "params_sha256": params_hash, "result_sha256": result_hash,
            "network_allowed": ctx.network_allowed,
            "agent_role": "host agent is the scientist; Sia executed the named tool only",
        }
        self.executions[envelope["execution_id"]] = envelope
        if self.workspace is not None:
            self.workspace.record_provenance(
                f"tool.invoke:{tool_id}",
                {"execution_id": envelope["execution_id"],
                 "params_sha256": params_hash, "result_sha256": result_hash})
        return envelope

    def capabilities(self):
        return {
            "name": "Sia Research Lab", "toolkit": "Sia Research Toolkit",
            "version": self.version, "protocol": "Sia Research Protocol (SRP)",
            "protocol_version": PROTOCOL_VERSION,
            "philosophy": "Sia is the laboratory. The agent is the scientist.",
            "engines": len(self.registry.engines),
            "tools": len(self.registry.tools),
            "engine_ids": sorted(self.registry.engines),
            "optional_backends": backends(),
            "mandatory_paid_services": False,
            "internal_llm_required": False,
            "interfaces": ["python-sdk", "cli", "mcp-stdio", "rest-openapi",
                           "srp-json"],
            "operations": sorted(OPERATIONS),
        }

    # ----- plugins -----
    def register_plugin_tool(self, tool_id, engine, purpose, handler,
                             input_schema=None, output_schema=None,
                             permissions=("compute",), plugin_name="plugin",
                             limitations=()):
        spec = ToolSpec(
            id=tool_id, engine=engine, purpose=purpose,
            input_schema=input_schema or {"type": "object"},
            output_schema=output_schema or {"type": "object"},
            handler=handler, permissions=list(permissions),
            limitations=list(limitations))
        return self.registry.register_plugin_tool(spec, plugin_name)

    # ----- skills / prompts discovery (files shipped beside the package) -----
    def _find_dir(self, name):
        for base in (self.root, os.getcwd(),
                     os.path.dirname(os.path.dirname(
                         os.path.dirname(os.path.abspath(__file__))))):
            candidate = os.path.join(base, name)
            if os.path.isdir(candidate):
                return candidate
        return None

    def list_skills(self):
        root = self._find_dir("skills")
        skills = []
        if root:
            for entry in sorted(os.listdir(root)):
                skill_md = os.path.join(root, entry, "SKILL.md")
                if os.path.isfile(skill_md):
                    skills.append({"id": entry, "path": skill_md})
                elif entry.endswith(".md"):
                    skills.append({"id": entry[:-3],
                                   "path": os.path.join(root, entry)})
        return {"skills": skills, "count": len(skills),
                "note": "Progressive disclosure: load only the skill you need."}

    def load_skill(self, skill_id):
        for s in self.list_skills()["skills"]:
            if s["id"] == skill_id:
                with open(s["path"]) as fh:
                    return {"id": skill_id, "content": fh.read()}
        raise NotFoundError(f"skill {skill_id} not found")

    def list_prompts(self):
        root = self._find_dir("prompts")
        prompts = []
        if root:
            for entry in sorted(os.listdir(root)):
                if entry.endswith(".md"):
                    prompts.append({"id": entry[:-3],
                                    "path": os.path.join(root, entry)})
        return {"prompts": prompts, "count": len(prompts)}

    def get_prompt(self, prompt_id, variables=None):
        for p in self.list_prompts()["prompts"]:
            if p["id"] == prompt_id:
                with open(p["path"]) as fh:
                    text = fh.read()
                for k, v in (variables or {}).items():
                    text = text.replace("{{" + k + "}}", str(v))
                return {"id": prompt_id, "content": text,
                        "note": "Prompts are optional and adaptable; the host agent may modify or ignore them."}
        raise NotFoundError(f"prompt {prompt_id} not found")

    # ----- workspaces / graphs -----
    def create_workspace(self, path, name=None, objective=None):
        self.workspace = Workspace.create(path, name, objective)
        self.knowledge = self.workspace.knowledge
        return self.workspace.to_dict()

    def open_workspace(self, path):
        self.workspace = Workspace.open(path)
        self.knowledge = self.workspace.knowledge
        return self.workspace.to_dict()

    def create_graph(self, name="", nodes=None):
        graph = ExecutionGraph(name=name)
        for node in nodes or []:
            graph.add_node(node["id"], node["tool"], node.get("params"),
                           node.get("depends_on"), node.get("condition"),
                           node.get("repeat", 1))
        self.graphs[graph.id] = graph
        return graph

    def get_graph(self, graph_id):
        if graph_id not in self.graphs:
            raise NotFoundError(f"graph {graph_id} not found")
        return self.graphs[graph_id]

    def validate(self, checks=None):
        """Self-validation: registry integrity + smoke computations with
        known answers. Reports real pass/fail, never assumed."""
        results = []
        def check(name, fn):
            try:
                ok, detail = fn()
                results.append({"check": name, "passed": bool(ok),
                                "detail": detail})
            except Exception as e:
                results.append({"check": name, "passed": False,
                                "detail": f"{type(e).__name__}: {e}"})
        check("engines==50", lambda: (len(self.registry.engines) == 50,
                                      len(self.registry.engines)))
        check("every engine has tools", lambda: (
            all(any(t.engine == e for t in self.registry.tools.values())
                for e in self.registry.engines), ""))
        import math
        env = self.invoke("sia.numeric.integrate",
                          {"expression": "sin(x)", "a": 0, "b": math.pi,
                           "n": 2000})
        check("integral sin 0..pi == 2",
              lambda: (abs(env["result"]["value"] - 2) < 1e-9,
                       env["result"]["value"]))
        env2 = self.invoke("sia.logic.truth_table",
                           {"expression": "a or not a"})
        check("tautology detection", lambda: (env2["result"]["tautology"], ""))
        return {"checks": results,
                "passed": sum(r["passed"] for r in results),
                "total": len(results),
                "all_passed": all(r["passed"] for r in results)}


# ---------- SRP protocol dispatch ----------
def _op_capabilities(lab, p):
    return lab.capabilities()

def _op_engines_list(lab, p):
    return {"engines": lab.registry.list_engines()}

def _op_engines_describe(lab, p):
    return lab.registry.describe_engine(p["engine_id"])

def _op_tools_list(lab, p):
    return {"tools": lab.registry.list_tools(p.get("engine"))}

def _op_tools_describe(lab, p):
    return lab.registry.describe_tool(p["tool_id"])

def _op_tools_invoke(lab, p):
    return lab.invoke(p["tool_id"], p.get("params", {}),
                      network_allowed=bool(p.get("network_allowed", False)))

def _op_skills_list(lab, p):
    return lab.list_skills()

def _op_skills_load(lab, p):
    return lab.load_skill(p["skill_id"])

def _op_prompts_list(lab, p):
    return lab.list_prompts()

def _op_prompts_get(lab, p):
    return lab.get_prompt(p["prompt_id"], p.get("variables"))

def _op_workspace_create(lab, p):
    return lab.create_workspace(p["path"], p.get("name"), p.get("objective"))

def _op_workspace_open(lab, p):
    return lab.open_workspace(p["path"])

def _op_graph_create(lab, p):
    graph = lab.create_graph(p.get("name", ""), p.get("nodes"))
    return {"graph_id": graph.id, "nodes": list(graph.nodes.values()),
            "status": graph.status}

def _op_graph_update(lab, p):
    graph = lab.get_graph(p["graph_id"])
    if p.get("add_node"):
        n = p["add_node"]
        graph.add_node(n["id"], n["tool"], n.get("params"),
                       n.get("depends_on"), n.get("condition"),
                       n.get("repeat", 1))
    if p.get("remove_node"):
        graph.remove_node(p["remove_node"])
    if p.get("update_node"):
        u = dict(p["update_node"]); nid = u.pop("id")
        graph.update_node(nid, **u)
    return graph.report()

def _op_graph_execute(lab, p):
    graph = lab.get_graph(p["graph_id"])
    ctx = lab.context(network_allowed=bool(p.get("network_allowed", False)))
    return graph.execute(lab, ctx=ctx,
                         parallel=bool(p.get("parallel", True)))

def _op_execution_status(lab, p):
    if p.get("graph_id"):
        return lab.get_graph(p["graph_id"]).report()
    if p.get("execution_id"):
        env = lab.executions.get(p["execution_id"])
        if not env:
            raise NotFoundError("execution not found")
        return env
    raise ValidationError("provide graph_id or execution_id")

def _op_execution_cancel(lab, p):
    return lab.get_graph(p["graph_id"]).cancel()

def _op_execution_resume(lab, p):
    graph = ExecutionGraph.resume(p["checkpoint_path"])
    lab.graphs[graph.id] = graph
    if p.get("execute"):
        ctx = lab.context(network_allowed=bool(p.get("network_allowed", False)))
        return graph.execute(lab, ctx=ctx)
    return graph.report()

def _op_evidence_query(lab, p):
    if p.get("claim_id"):
        return lab.knowledge.claim_report(p["claim_id"])
    return {"claims": list(lab.knowledge.claims.values()),
            "evidence": list(lab.knowledge.evidence.values())}

def _op_artifacts_export(lab, p):
    if lab.workspace is None:
        raise ValidationError("no workspace open")
    if p.get("format") == "ro-crate":
        return lab.workspace.ro_crate()
    if p.get("format") == "prov":
        return lab.workspace.prov_json()
    return lab.workspace.export_zip(p["dest_path"])

def _op_resources_inspect(lab, p):
    return lab.invoke("sia.hardware.discover", {})["result"]

def _op_plugins_register(lab, p):
    raise ValidationError(
        "Plugin tools carry executable handlers and must be registered "
        "through the Python SDK (lab.register_plugin_tool), not over the "
        "wire protocol. This prevents remote code registration.")

def _op_validation_run(lab, p):
    return lab.validate()


OPERATIONS = {
    "sia.capabilities.list": _op_capabilities,
    "sia.engines.list": _op_engines_list,
    "sia.engines.describe": _op_engines_describe,
    "sia.tools.list": _op_tools_list,
    "sia.tools.describe": _op_tools_describe,
    "sia.tools.invoke": _op_tools_invoke,
    "sia.skills.list": _op_skills_list,
    "sia.skills.load": _op_skills_load,
    "sia.prompts.list": _op_prompts_list,
    "sia.prompts.get": _op_prompts_get,
    "sia.workspace.create": _op_workspace_create,
    "sia.workspace.open": _op_workspace_open,
    "sia.graph.create": _op_graph_create,
    "sia.graph.update": _op_graph_update,
    "sia.graph.execute": _op_graph_execute,
    "sia.execution.status": _op_execution_status,
    "sia.execution.cancel": _op_execution_cancel,
    "sia.execution.resume": _op_execution_resume,
    "sia.evidence.query": _op_evidence_query,
    "sia.artifacts.export": _op_artifacts_export,
    "sia.resources.inspect": _op_resources_inspect,
    "sia.plugins.register": _op_plugins_register,
    "sia.validation.run": _op_validation_run,
}


def dispatch(lab, operation, params=None, protocol_version=None):
    """SRP entry point with version negotiation and structured errors."""
    from .errors import SiaError, VersionMismatch
    started = time.time()
    try:
        if protocol_version and protocol_version.split(".")[0] != \
                PROTOCOL_VERSION.split(".")[0]:
            raise VersionMismatch(
                f"protocol major version mismatch: client {protocol_version}, "
                f"server {PROTOCOL_VERSION}")
        if operation not in OPERATIONS:
            raise NotFoundError(f"unknown SRP operation {operation}",
                                details={"operations": sorted(OPERATIONS)})
        result = OPERATIONS[operation](lab, params or {})
        return {"ok": True, "operation": operation,
                "protocol_version": PROTOCOL_VERSION,
                "duration_s": time.time() - started, "result": result}
    except SiaError as e:
        return {"ok": False, "operation": operation,
                "protocol_version": PROTOCOL_VERSION,
                "duration_s": time.time() - started, **e.to_dict()}
    except Exception as e:  # never leak a stack trace as a result
        return {"ok": False, "operation": operation,
                "protocol_version": PROTOCOL_VERSION,
                "duration_s": time.time() - started,
                "error": {"code": "internal_error",
                          "message": f"{type(e).__name__}: {e}",
                          "details": {}}}
