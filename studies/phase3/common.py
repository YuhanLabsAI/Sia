#!/usr/bin/env python3
"""Shared infrastructure for Sia Phase III cross-domain studies.

Philosophy: the host agent is the scientist; Sia is the laboratory.
This module is study-level infrastructure (not core engine code). It
records every Sia tool invocation the agent chose to make (execution
graph + evidence records), and builds a reproducibility package per
study: config, seeds, environment manifest, dataset hashes, raw and
processed results, figures/tables, negative results, limitations,
SHA-256 manifest, RO-Crate export and W3C PROV export (stdlib only).

No internal LLM, zero paid services. Deterministic by construction:
wall-clock timestamps are never written into results; the fixed study
date below is used instead so reruns on the same machine hash-match
(timing measurements, where a study records them, are the documented
exception and are labelled as such in that study).
"""
import hashlib
import json
import os
import platform
import sys

STUDY_DATE = "2026-12-28"
COMMIT_SHA_PLACEHOLDER = (
    "COMMIT_SHA_PLACEHOLDER: this checkout has no local .git directory; "
    "replace with the real commit SHA when the study is committed. "
    "Do not treat this placeholder as a verified revision."
)
PHASE3_DIR = os.path.dirname(os.path.abspath(__file__))
REPO_ROOT = os.path.abspath(os.path.join(PHASE3_DIR, "..", ".."))
sys.path.insert(0, os.path.join(REPO_ROOT, "src"))

from sia import SiaLab  # noqa: E402


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: str) -> str:
    with open(path, "rb") as fh:
        return sha256_bytes(fh.read())


def canonical_json(obj) -> str:
    return json.dumps(obj, indent=2, sort_keys=True, ensure_ascii=False) + "\n"


def write_text(path: str, text: str) -> str:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(text)
    return path


def write_json(path: str, obj) -> str:
    return write_text(path, canonical_json(obj))


def environment_manifest() -> dict:
    """Environment + dependency versions actually present (never invented)."""
    deps = {}
    for name in ("numpy", "scipy", "sympy", "pandas"):
        try:
            mod = __import__(name)
            deps[name] = getattr(mod, "__version__", "unknown")
        except Exception:
            deps[name] = None  # not installed; recorded, not guessed
    lab_caps = SiaLab().capabilities()
    return {
        "study_date": STUDY_DATE,
        "commit_sha": COMMIT_SHA_PLACEHOLDER,
        "python": sys.version.split()[0],
        "platform": platform.platform(),
        "machine": platform.machine(),
        "sia_version": lab_caps["version"],
        "sia_protocol_version": lab_caps["protocol_version"],
        "sia_engines": lab_caps["engines"],
        "sia_tools": lab_caps["tools"],
        "optional_dependencies_present": deps,
        "mandatory_paid_services": False,
        "internal_llm_required": False,
        "rerun_command_template": (
            "cd <repo-root> && PYTHONPATH=src python3 "
            "studies/phase3/<study-dir>/run_study.py"
        ),
    }


class StudyContext:
    """Records the agent's chosen tool invocations as an execution graph.

    The agent chooses tools freely; nothing here imposes a pipeline.
    Failed invocations are recorded as negative results, never hidden.
    """

    def __init__(self, study_id: str):
        self.study_id = study_id
        self.lab = SiaLab()
        self.nodes = []          # execution graph nodes, in call order
        self.evidence = []       # evidence records (claim/stance/source)
        self.negative_results = []
        self.log_lines = []

    def log(self, msg: str):
        self.log_lines.append(msg)
        print(f"[{self.study_id}] {msg}")

    def invoke(self, tool_id: str, params: dict, purpose: str,
               expect_failure: bool = False):
        """Invoke a Sia tool; record node + provenance hash of params/result."""
        node_id = f"n{len(self.nodes) + 1:02d}"
        params_hash = sha256_bytes(
            json.dumps(params, sort_keys=True, default=str).encode())
        try:
            envelope = self.lab.invoke(tool_id, params)
            result = envelope["result"]
            node = {
                "id": node_id, "tool": tool_id, "purpose": purpose,
                "status": "ok", "params_sha256": params_hash,
                "result_sha256": sha256_bytes(
                    json.dumps(result, sort_keys=True, default=str).encode()),
                "depends_on": [self.nodes[-1]["id"]] if self.nodes else [],
            }
            self.nodes.append(node)
            self.log(f"{node_id} {tool_id} ok — {purpose}")
            return result
        except Exception as exc:  # recorded, never silently swallowed
            node = {
                "id": node_id, "tool": tool_id, "purpose": purpose,
                "status": "failed", "params_sha256": params_hash,
                "error_type": type(exc).__name__, "error": str(exc),
                "expected_failure_probe": expect_failure,
                "depends_on": [self.nodes[-1]["id"]] if self.nodes else [],
            }
            self.nodes.append(node)
            self.negative_results.append({
                "kind": "tool_invocation_failure", "tool": tool_id,
                "purpose": purpose, "error_type": type(exc).__name__,
                "error": str(exc),
                "interpretation": (
                    "Deliberate probe of a known limitation; kept as a "
                    "negative result." if expect_failure else
                    "Unexpected failure; kept as a negative result and "
                    "the study continued only where scientifically valid."),
            })
            self.log(f"{node_id} {tool_id} FAILED ({type(exc).__name__}: "
                     f"{exc}) — recorded as negative result")
            return None

    def add_evidence(self, claim_id, stance, description, source_id,
                     locator="", limitations=None):
        rec = {
            "id": f"ev{len(self.evidence) + 1:02d}",
            "claim_id": claim_id, "stance": stance,
            "description": description, "source_id": source_id,
            "locator": locator, "limitations": limitations or [],
            "recorded": STUDY_DATE,
        }
        self.evidence.append(rec)
        return rec

    def add_negative(self, kind, description, interpretation):
        self.negative_results.append({
            "kind": kind, "description": description,
            "interpretation": interpretation})

    def execution_graph(self) -> dict:
        return {
            "study_id": self.study_id,
            "note": ("Tools were chosen freely by the host agent (the "
                     "scientist); Sia supplied the instruments. This "
                     "graph records what was actually executed, in order, "
                     "including failures. It is not a mandatory pipeline."),
            "nodes": self.nodes,
            "tool_count": len(self.nodes),
            "failed_count": sum(1 for n in self.nodes
                                if n["status"] == "failed"),
        }


# ---------------------------------------------------------------- figures
def svg_line_chart(xs, series, title, x_label="", y_label="",
                   width=720, height=420):
    """Minimal stdlib SVG line chart. series: {label: [y,...]}."""
    all_y = [y for ys in series.values() for y in ys if y is not None]
    if not all_y:
        return "<svg xmlns='http://www.w3.org/2000/svg'></svg>\n"
    ymin, ymax = min(all_y), max(all_y)
    if ymin == ymax:
        ymin, ymax = ymin - 1, ymax + 1
    xmin, xmax = min(xs), max(xs)
    if xmin == xmax:
        xmax = xmin + 1
    ml, mr, mt, mb = 70, 20, 40, 55
    pw, ph = width - ml - mr, height - mt - mb
    colors = ["#1a5276", "#b03a2e", "#1e8449", "#7d3c98", "#b7950b",
              "#117a65"]
    def px(x):
        return ml + (x - xmin) / (xmax - xmin) * pw
    def py(y):
        return mt + (ymax - y) / (ymax - ymin) * ph
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' "
           f"height='{height}' font-family='sans-serif' font-size='12'>",
           f"<rect width='100%' height='100%' fill='white'/>",
           f"<text x='{width/2}' y='22' text-anchor='middle' "
           f"font-size='15' font-weight='bold'>{title}</text>"]
    for i in range(6):
        yv = ymin + (ymax - ymin) * i / 5
        out.append(f"<line x1='{ml}' y1='{py(yv):.1f}' x2='{ml+pw}' "
                   f"y2='{py(yv):.1f}' stroke='#ddd'/>")
        out.append(f"<text x='{ml-6}' y='{py(yv)+4:.1f}' "
                   f"text-anchor='end'>{yv:.3g}</text>")
    out.append(f"<line x1='{ml}' y1='{mt+ph}' x2='{ml+pw}' y2='{mt+ph}' "
               f"stroke='black'/><line x1='{ml}' y1='{mt}' x2='{ml}' "
               f"y2='{mt+ph}' stroke='black'/>")
    out.append(f"<text x='{ml+pw/2}' y='{height-8}' text-anchor='middle'>"
               f"{x_label}</text>")
    out.append(f"<text x='16' y='{mt+ph/2}' text-anchor='middle' "
               f"transform='rotate(-90 16 {mt+ph/2})'>{y_label}</text>")
    for idx, (label, ys) in enumerate(series.items()):
        pts = " ".join(f"{px(x):.1f},{py(y):.1f}"
                       for x, y in zip(xs, ys) if y is not None)
        c = colors[idx % len(colors)]
        out.append(f"<polyline points='{pts}' fill='none' stroke='{c}' "
                   f"stroke-width='2'/>")
        out.append(f"<text x='{ml+10+idx*170}' y='{mt-12}' fill='{c}'>"
                   f"{label}</text>")
    out.append("</svg>\n")
    return "\n".join(out)


def svg_bar_chart(labels, values, title, y_label="", width=720, height=420,
                  errors=None):
    ymin = min(0.0, min(values))
    ymax = max(values) * 1.15 if max(values) > 0 else 1.0
    if errors:
        ymax = max(ymax, max(v + e for v, e in zip(values, errors)) * 1.1)
        ymin = min(ymin, min(v - e for v, e in zip(values, errors)))
    ml, mr, mt, mb = 70, 20, 40, 80
    pw, ph = width - ml - mr, height - mt - mb
    def py(y):
        return mt + (ymax - y) / (ymax - ymin) * ph
    bw = pw / max(len(labels), 1) * 0.62
    step = pw / max(len(labels), 1)
    out = [f"<svg xmlns='http://www.w3.org/2000/svg' width='{width}' "
           f"height='{height}' font-family='sans-serif' font-size='12'>",
           f"<rect width='100%' height='100%' fill='white'/>",
           f"<text x='{width/2}' y='22' text-anchor='middle' "
           f"font-size='15' font-weight='bold'>{title}</text>"]
    for i in range(6):
        yv = ymin + (ymax - ymin) * i / 5
        out.append(f"<line x1='{ml}' y1='{py(yv):.1f}' x2='{ml+pw}' "
                   f"y2='{py(yv):.1f}' stroke='#ddd'/>")
        out.append(f"<text x='{ml-6}' y='{py(yv)+4:.1f}' "
                   f"text-anchor='end'>{yv:.3g}</text>")
    out.append(f"<line x1='{ml}' y1='{py(0):.1f}' x2='{ml+pw}' "
               f"y2='{py(0):.1f}' stroke='black'/>")
    out.append(f"<text x='16' y='{mt+ph/2}' text-anchor='middle' "
               f"transform='rotate(-90 16 {mt+ph/2})'>{y_label}</text>")
    for i, (lab, v) in enumerate(zip(labels, values)):
        x = ml + step * i + (step - bw) / 2
        top, bot = py(max(v, 0)), py(min(v, 0))
        out.append(f"<rect x='{x:.1f}' y='{top:.1f}' width='{bw:.1f}' "
                   f"height='{max(bot-top,1):.1f}' fill='#1a5276'/>")
        if errors:
            e = errors[i]
            cx = x + bw / 2
            out.append(f"<line x1='{cx:.1f}' y1='{py(v-e):.1f}' "
                       f"x2='{cx:.1f}' y2='{py(v+e):.1f}' stroke='#b03a2e' "
                       f"stroke-width='2'/>")
        out.append(f"<text x='{x+bw/2:.1f}' y='{mt+ph+16}' "
                   f"text-anchor='end' transform='rotate(-30 {x+bw/2:.1f} "
                   f"{mt+ph+16})'>{lab}</text>")
        out.append(f"<text x='{x+bw/2:.1f}' y='{top-5:.1f}' "
                   f"text-anchor='middle'>{v:.3g}</text>")
    out.append("</svg>\n")
    return "\n".join(out)


# ------------------------------------------------- reproducibility package
EXPORT_FILES = {os.path.join("reproducibility", "ro-crate-metadata.json"),
                os.path.join("reproducibility", "prov.json")}


def _package_files(study_dir, exclude_exports=False):
    """All package files except the manifest itself (sorted, relative).

    With exclude_exports, the RO-Crate/PROV files are also excluded:
    they must not hash each other (circular, non-deterministic). The
    SHA-256 manifest, written last, covers them authoritatively.
    """
    rels = []
    for dirpath, _dirs, files in os.walk(study_dir):
        for name in files:
            full = os.path.join(dirpath, name)
            rel = os.path.relpath(full, study_dir)
            if rel == os.path.join("reproducibility", "manifest.sha256"):
                continue
            if exclude_exports and rel in EXPORT_FILES:
                continue
            rels.append(rel)
    return sorted(rels)


def export_ro_crate(study_dir, meta):
    """RO-Crate 1.1 metadata (JSON-LD) for a study package. Stdlib only."""
    files = _package_files(study_dir, exclude_exports=True)
    graph = [
        {"@id": "ro-crate-metadata.json", "@type": "CreativeWork",
         "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"},
         "about": {"@id": "./"}},
        {"@id": "./", "@type": "Dataset",
         "name": meta.get("title", meta.get("study_id", "study")),
         "description": meta.get("question", ""),
         "datePublished": STUDY_DATE,
         "license": "Apache-2.0",
         "hasPart": [{"@id": f} for f in files]},
    ]
    for f in files:
        full = os.path.join(study_dir, f)
        graph.append({
            "@id": f, "@type": "File",
            "name": os.path.basename(f),
            "contentSize": str(os.path.getsize(full)),
            "sha256": sha256_file(full),
            "encodingFormat": ("application/json" if f.endswith(".json")
                               else "text/markdown" if f.endswith(".md")
                               else "text/csv" if f.endswith(".csv")
                               else "image/svg+xml" if f.endswith(".svg")
                               else "text/plain"),
        })
    crate = {"@context": "https://w3id.org/ro/crate/1.1/context",
             "@graph": graph}
    return write_json(os.path.join(study_dir, "reproducibility",
                                   "ro-crate-metadata.json"), crate)


def export_prov(study_dir, meta, graph_nodes):
    """W3C PROV-JSON: entities (files), activities (tool calls), agent."""
    files = _package_files(study_dir, exclude_exports=True)
    entities = {}
    for f in files:
        entities[f"sia:{f}"] = {
            "prov:type": "prov:Entity",
            "sia:sha256": sha256_file(os.path.join(study_dir, f)),
        }
    activities = {}
    for node in graph_nodes:
        activities[f"sia:{node['id']}"] = {
            "prov:type": "sia:ToolInvocation",
            "sia:tool": node["tool"], "sia:purpose": node["purpose"],
            "sia:status": node["status"],
            "sia:params_sha256": node["params_sha256"],
        }
    prov = {
        "prefix": {"prov": "http://www.w3.org/ns/prov#",
                   "sia": "https://yuhanlabs.com/sia/phase3/"},
        "entity": entities,
        "activity": activities,
        "agent": {
            "sia:host-agent": {
                "prov:type": "prov:Agent",
                "sia:role": "scientist (host agent); Sia is the laboratory",
            },
            "sia:laboratory": {
                "prov:type": "prov:SoftwareAgent",
                "sia:role": "Sia Research Lab instruments",
                "sia:version": meta.get("sia_version", "0.2.0"),
            },
        },
        "wasAssociatedWith": {
            f"_:assoc{i}": {"prov:activity": f"sia:{n['id']}",
                            "prov:agent": "sia:host-agent"}
            for i, n in enumerate(graph_nodes)
        },
        "note": ("PROV export of the executed study package. Activities "
                 "are the tool invocations actually performed, including "
                 "failures; entities are package files with SHA-256."),
    }
    return write_json(os.path.join(study_dir, "reproducibility",
                                   "prov.json"), prov)


def write_sha_manifest(study_dir):
    lines = []
    for rel in _package_files(study_dir):
        lines.append(f"{sha256_file(os.path.join(study_dir, rel))}  {rel}")
    return write_text(os.path.join(study_dir, "reproducibility",
                                   "manifest.sha256"),
                      "\n".join(lines) + "\n")


def verify_sha_manifest(study_dir):
    """Return (ok, problems) checking every manifest entry."""
    path = os.path.join(study_dir, "reproducibility", "manifest.sha256")
    problems = []
    with open(path, encoding="utf-8") as fh:
        for line in fh:
            line = line.strip()
            if not line:
                continue
            digest, rel = line.split("  ", 1)
            full = os.path.join(study_dir, rel)
            if not os.path.exists(full):
                problems.append(f"missing: {rel}")
            elif sha256_file(full) != digest:
                problems.append(f"hash mismatch: {rel}")
    return (not problems), problems


def build_package(study_dir, meta, config, results, report_md, ctx,
                  data_files=None, figures=None, tables=None):
    """Write the full reproducibility package for one study.

    data_files/figures/tables: {relative_path: text_content}.
    Order matters: exports hash the other files, so they are written
    last-but-one and the SHA manifest last of all.
    """
    os.makedirs(study_dir, exist_ok=True)
    env = environment_manifest()
    meta = dict(meta)
    meta.setdefault("sia_version", env["sia_version"])
    meta["commit_sha"] = COMMIT_SHA_PLACEHOLDER
    meta["study_date"] = STUDY_DATE
    write_json(os.path.join(study_dir, "config.json"), config)
    write_json(os.path.join(study_dir, "study_meta.json"), meta)
    write_json(os.path.join(study_dir, "environment.json"), env)
    for rel, content in (data_files or {}).items():
        write_text(os.path.join(study_dir, rel), content)
    # dataset hashes recorded explicitly (also in manifest / RO-Crate)
    dataset_hashes = {
        rel: sha256_file(os.path.join(study_dir, rel))
        for rel in (data_files or {})}
    results = dict(results)
    results["dataset_sha256"] = dataset_hashes
    results["negative_results"] = ctx.negative_results
    write_json(os.path.join(study_dir, "results.json"), results)
    write_json(os.path.join(study_dir, "evidence.json"),
               {"study_id": meta["study_id"], "records": ctx.evidence})
    write_json(os.path.join(study_dir, "execution_graph.json"),
               ctx.execution_graph())
    for rel, content in (figures or {}).items():
        write_text(os.path.join(study_dir, rel), content)
    for rel, content in (tables or {}).items():
        write_text(os.path.join(study_dir, rel), content)
    write_text(os.path.join(study_dir, "REPORT.md"), report_md)
    write_text(os.path.join(study_dir, "run.log"),
               "\n".join(ctx.log_lines) + "\n")
    write_json(os.path.join(study_dir, "reproducibility", "package.json"), {
        "study_id": meta["study_id"],
        "commit_sha": COMMIT_SHA_PLACEHOLDER,
        "environment_file": "../environment.json",
        "config_file": "../config.json",
        "seeds": config.get("seeds", {}),
        "dataset_sha256": dataset_hashes,
        "raw_results": "../results.json",
        "evaluation_script": "../run_study.py",
        "report": "../REPORT.md",
        "evidence": "../evidence.json",
        "execution_graph": "../execution_graph.json",
        "negative_results": "embedded in ../results.json and REPORT.md",
        "limitations": meta.get("limitations", []),
        "sha256_manifest": "manifest.sha256",
        "ro_crate": "ro-crate-metadata.json",
        "w3c_prov": "prov.json",
        "rerun_command": (
            f"cd <repo-root> && PYTHONPATH=src python3 "
            f"studies/phase3/{os.path.basename(study_dir)}/run_study.py"),
        "verify_command": (
            "cd <repo-root> && PYTHONPATH=src python3 "
            "studies/phase3/reproducibility/validate_packages.py"),
    })
    # RO-Crate/PROV exclude each other (no circular hashing); the
    # manifest, written last, covers every file including exports.
    export_ro_crate(study_dir, meta)
    export_prov(study_dir, meta, ctx.nodes)
    write_sha_manifest(study_dir)
    ok, problems = verify_sha_manifest(study_dir)
    ctx.log(f"package built at {study_dir}; manifest verify ok={ok} "
            f"{problems}")
    return ok


def report_scaffold(meta, sections):
    """Standard final-report structure; sections is an ordered dict."""
    out = [f"# {meta['title']}", "",
           f"- Study id: `{meta['study_id']}`",
           f"- Domain: {meta['domain']}",
           f"- Date: {STUDY_DATE} (Phase III)",
           f"- Data provenance: {meta['data_provenance']}",
           "- Philosophy: host agent = scientist, Sia = laboratory; "
           "tools chosen freely by the agent, no mandatory pipeline; "
           "no internal LLM; zero paid services.",
           ""]
    for heading, body in sections.items():
        out += [f"## {heading}", "", body.rstrip(), ""]
    out += ["## Reproducibility package", "",
            "This directory is the package: `config.json` (config + "
            "seeds), `environment.json` (environment/dependency "
            "manifest, commit-SHA placeholder — this checkout has no "
            "local .git), data files with SHA-256 in `results.json`, "
            "`results.json` (raw + processed results, negative "
            "results), `evidence.json`, `execution_graph.json`, "
            "`figures/`, `tables/`, `run.log`, and "
            "`reproducibility/` (package.json, manifest.sha256, "
            "ro-crate-metadata.json, prov.json).",
            "",
            "Rerun:",
            "",
            "```bash",
            f"cd <repo-root> && PYTHONPATH=src python3 "
            f"studies/phase3/{meta['study_dir']}/run_study.py",
            "```",
            ""]
    return "\n".join(out)
