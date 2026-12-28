"""Capability / engine / tool registry with JSON-Schema-style validation.

Sia is agent-operated: the registry only describes and dispatches instruments.
It never decides research objectives or scientific conclusions.
"""
from __future__ import annotations

import time
import uuid
from dataclasses import dataclass, field, asdict

from .errors import ValidationError, NotFoundError, PermissionDenied

_TYPES = {
    "string": str, "number": (int, float), "integer": int,
    "boolean": bool, "array": list, "object": dict, "null": type(None),
}


def validate_schema(value, schema, path="$"):
    """Validate value against a JSON-Schema subset. Raises ValidationError."""
    if not schema:
        return
    t = schema.get("type")
    if t:
        types = t if isinstance(t, list) else [t]
        ok = False
        for name in types:
            py = _TYPES.get(name)
            if py is None:
                continue
            if name == "integer" and isinstance(value, bool):
                continue
            if name == "number" and isinstance(value, bool):
                continue
            if isinstance(value, py):
                ok = True
                break
        if not ok:
            raise ValidationError(
                f"{path}: expected type {t}, got {type(value).__name__}",
                details={"path": path, "expected": t})
    if "enum" in schema and value not in schema["enum"]:
        raise ValidationError(f"{path}: {value!r} not in {schema['enum']}",
                              details={"path": path})
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        if "minimum" in schema and value < schema["minimum"]:
            raise ValidationError(f"{path}: below minimum {schema['minimum']}")
        if "maximum" in schema and value > schema["maximum"]:
            raise ValidationError(f"{path}: above maximum {schema['maximum']}")
        if "exclusiveMinimum" in schema and value <= schema["exclusiveMinimum"]:
            raise ValidationError(f"{path}: must exceed {schema['exclusiveMinimum']}")
    if isinstance(value, str):
        if "minLength" in schema and len(value) < schema["minLength"]:
            raise ValidationError(f"{path}: shorter than minLength")
        if "pattern" in schema:
            import re
            if not re.search(schema["pattern"], value):
                raise ValidationError(f"{path}: does not match pattern")
    if isinstance(value, list):
        if "minItems" in schema and len(value) < schema["minItems"]:
            raise ValidationError(f"{path}: fewer than minItems")
        if "maxItems" in schema and len(value) > schema["maxItems"]:
            raise ValidationError(f"{path}: more than maxItems")
        if "items" in schema:
            for i, item in enumerate(value):
                validate_schema(item, schema["items"], f"{path}[{i}]")
    if isinstance(value, dict):
        for req in schema.get("required", []):
            if req not in value:
                raise ValidationError(f"{path}: missing required '{req}'",
                                      details={"path": path, "missing": req})
        props = schema.get("properties", {})
        if schema.get("additionalProperties") is False:
            extra = set(value) - set(props)
            if extra:
                raise ValidationError(f"{path}: unexpected keys {sorted(extra)}")
        for k, sub in props.items():
            if k in value:
                validate_schema(value[k], sub, f"{path}.{k}")


@dataclass
class EngineSpec:
    id: str
    name: str
    category: str
    purpose: str
    version: str = "0.3.0"

    def to_dict(self):
        return asdict(self)


@dataclass
class ToolSpec:
    id: str
    engine: str
    purpose: str
    input_schema: dict
    output_schema: dict
    handler: object = field(repr=False, compare=False)
    version: str = "0.3.0"
    permissions: list = field(default_factory=lambda: ["compute"])
    resources: dict = field(default_factory=lambda: {
        "cpu": "low", "memory_mb": 128, "gpu": False, "network": False,
        "paid_service": False})
    limitations: list = field(default_factory=list)
    validation: list = field(default_factory=list)
    provenance: str = "Records tool id, version, parameters hash, timestamps and result hash in the execution record."
    failure_conditions: list = field(default_factory=list)
    scientific_basis: str = ""

    def describe(self):
        d = asdict(self)
        d.pop("handler", None)
        return d


class Context:
    """Execution context handed to tools. Carries permissions, not judgment."""

    def __init__(self, lab=None, network_allowed=False, permissions=None,
                 workspace=None, budget=None):
        self.lab = lab
        self.network_allowed = network_allowed
        self.permissions = set(permissions or
                               ["compute", "filesystem:workspace", "sandbox"])
        if network_allowed:
            self.permissions.add("network")
        self.workspace = workspace
        self.budget = budget or {}


class Registry:
    def __init__(self):
        self.engines = {}
        self.tools = {}
        self.plugins = {}

    def add_engine(self, spec: EngineSpec):
        self.engines[spec.id] = spec
        return spec

    def add_tool(self, spec: ToolSpec):
        if spec.engine not in self.engines:
            raise ValidationError(f"unknown engine {spec.engine}")
        if spec.id in self.tools:
            raise ValidationError(f"duplicate tool id {spec.id}")
        self.tools[spec.id] = spec
        return spec

    def register_plugin_tool(self, spec: ToolSpec, plugin_name="plugin"):
        """Register an external tool. Caller-supplied handler; permissions
        declared on the spec are enforced at invoke time like built-ins."""
        if spec.engine not in self.engines:
            # plugins may introduce their own engine namespace
            self.add_engine(EngineSpec(
                id=spec.engine, name=spec.engine,
                category="plugin",
                purpose=f"Engine provided by plugin {plugin_name}"))
        self.add_tool(spec)
        self.plugins.setdefault(plugin_name, []).append(spec.id)
        return spec.describe()

    def list_engines(self):
        out = []
        for e in self.engines.values():
            d = e.to_dict()
            d["tools"] = sorted(t.id for t in self.tools.values()
                                if t.engine == e.id)
            out.append(d)
        return out

    def describe_engine(self, engine_id):
        if engine_id not in self.engines:
            raise NotFoundError(f"engine {engine_id} not found")
        d = self.engines[engine_id].to_dict()
        d["tools"] = [t.describe() for t in self.tools.values()
                      if t.engine == engine_id]
        return d

    def list_tools(self, engine=None):
        return [t.describe() for t in self.tools.values()
                if engine is None or t.engine == engine]

    def describe_tool(self, tool_id):
        if tool_id not in self.tools:
            raise NotFoundError(f"tool {tool_id} not found")
        return self.tools[tool_id].describe()

    def invoke(self, tool_id, params=None, ctx=None):
        if tool_id not in self.tools:
            raise NotFoundError(f"tool {tool_id} not found")
        spec = self.tools[tool_id]
        params = params or {}
        if not isinstance(params, dict):
            raise ValidationError("params must be an object")
        validate_schema(params, spec.input_schema)
        ctx = ctx or Context()
        missing = [p for p in spec.permissions if p not in ctx.permissions]
        if missing:
            raise PermissionDenied(
                f"tool {tool_id} requires permissions {missing}; "
                "grant them explicitly in the execution context",
                details={"missing_permissions": missing})
        started = time.time()
        result = spec.handler(params, ctx)
        if not isinstance(result, dict):
            result = {"result": result}
        validate_schema(result, spec.output_schema)
        return {
            "tool": spec.id, "tool_version": spec.version,
            "engine": spec.engine, "execution_id": uuid.uuid4().hex,
            "started_at": started, "duration_s": time.time() - started,
            "result": result,
        }
