"""Provenance claim-evidence graph, W3C PROV-JSON and RO-Crate 1.1
export, and structural verification of both formats.

The graph makes the chain claim <- evidence <- source explicit and
auditable: unsupported or only-contradicted claims, contradictory
evidence, orphan evidence, unknown sources, evidence without a locator,
retracted/corrected sources still cited as support, claim-support
cycles, and epistemic classifications stronger than the evidence.
It audits structure and recorded signals; it does not judge whether
evidence is actually sound -- that remains the host agent's work.

Exports never invent identity: agents/creators appear only when the
caller supplies them (plus the generic host-agent software agent).
Verification checks structure, reference resolution and, when artifact
contents are supplied, SHA-256/contentSize agreement. A hash match
proves integrity against the recorded hash, not authorship.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from collections import Counter, defaultdict

from .errors import ValidationError

STANCES = ("supports", "contradicts", "qualifies")
_STRONG_CLASSES = ("verified_fact", "experimentally_supported")
_SHA256_RE = re.compile(r"^[0-9a-f]{64}$")


def _canonical_sha(obj):
    return hashlib.sha256(json.dumps(
        obj, sort_keys=True, default=str).encode()).hexdigest()


def _source_status(source):
    """Retraction status from fields adapters already produce."""
    if not isinstance(source, dict):
        return "unknown"
    explicit = str(source.get("retraction_status") or "").lower()
    if explicit in ("retracted", "corrected", "expression_of_concern",
                    "no_signal_found"):
        return explicit
    if source.get("is_retracted") is True or source.get("retracted"):
        return "retracted"
    for upd in source.get("update-to") or source.get("update_to") or []:
        kind = str(upd.get("type", "")).lower() \
            if isinstance(upd, dict) else ""
        if "retract" in kind:
            return "retracted"
        if "concern" in kind:
            return "expression_of_concern"
        if "correction" in kind or "erratum" in kind:
            return "corrected"
    for t in source.get("publication_types") or []:
        if str(t).lower() == "retracted publication":
            return "retracted"
    return "no_signal_found"


def build_claim_evidence_graph(params, ctx=None):
    """Build + audit a claim-evidence-source graph from supplied records.

    claims:   [{id, text, classification?, supports_claim_ids?}]
    evidence: [{id, claim_id, stance, description?, source_id?,
                locator?, limitations?}]
    sources:  [{id, doi?, title?, is_retracted?/retraction_status?/
                update_to?/publication_types?, provenance?}]"""
    claims = params.get("claims")
    if not isinstance(claims, list) or not claims:
        raise ValidationError("claims must be a non-empty array")
    evidence = params.get("evidence") or []
    sources = params.get("sources") or []
    for name, rows in (("evidence", evidence), ("sources", sources)):
        if not isinstance(rows, list):
            raise ValidationError(f"{name} must be an array")
    claim_ids, source_ids = set(), set()
    for c in claims:
        if not isinstance(c, dict) or not c.get("id"):
            raise ValidationError("each claim needs an id")
        if c["id"] in claim_ids:
            raise ValidationError(f"duplicate claim id {c['id']}")
        claim_ids.add(c["id"])
    for s in sources:
        if not isinstance(s, dict) or not s.get("id"):
            raise ValidationError("each source needs an id")
        if s["id"] in source_ids:
            raise ValidationError(f"duplicate source id {s['id']}")
        source_ids.add(s["id"])
    source_by_id = {s["id"]: s for s in sources}

    nodes, edges, findings = [], [], []

    def finding(severity, code, message, **refs):
        findings.append({"severity": severity, "code": code,
                         "message": message, **refs})

    for c in claims:
        nodes.append({"id": c["id"], "kind": "claim",
                      "text": c.get("text"),
                      "classification": c.get("classification")})
    for s in sources:
        nodes.append({"id": s["id"], "kind": "source",
                      "doi": s.get("doi"), "title": s.get("title"),
                      "retraction_status": _source_status(s),
                      "provenance": s.get("provenance")})
        if not s.get("doi") and not s.get("provenance"):
            finding("warning", "source_without_identifier",
                    "source has neither DOI nor retrieval provenance",
                    source_id=s["id"])

    by_claim = defaultdict(list)
    seen_evidence = set()
    for e in evidence:
        if not isinstance(e, dict) or not e.get("id"):
            raise ValidationError("each evidence item needs an id")
        if e["id"] in seen_evidence:
            raise ValidationError(f"duplicate evidence id {e['id']}")
        seen_evidence.add(e["id"])
        if e.get("stance") not in STANCES:
            raise ValidationError(
                f"evidence stance must be one of {STANCES}")
        nodes.append({"id": e["id"], "kind": "evidence",
                      "stance": e["stance"],
                      "description": e.get("description"),
                      "locator": e.get("locator"),
                      "limitations": e.get("limitations") or []})
        if e.get("claim_id") not in claim_ids:
            finding("error", "orphan_evidence",
                    "evidence references an unknown claim",
                    evidence_id=e["id"], claim_id=e.get("claim_id"))
        else:
            by_claim[e["claim_id"]].append(e)
            edges.append({"from": e["id"], "to": e["claim_id"],
                          "relation": e["stance"]})
        sid = e.get("source_id")
        if sid is None:
            finding("warning", "evidence_without_source",
                    "evidence is not tied to a source record",
                    evidence_id=e["id"])
        elif sid not in source_ids:
            finding("error", "unknown_source",
                    "evidence references an unknown source",
                    evidence_id=e["id"], source_id=sid)
        else:
            edges.append({"from": e["id"], "to": sid,
                          "relation": "derived_from"})
            status = _source_status(source_by_id[sid])
            if status == "retracted" and e["stance"] == "supports":
                finding("error", "retracted_source_supporting",
                        "retracted source cited as supporting evidence",
                        evidence_id=e["id"], source_id=sid,
                        claim_id=e.get("claim_id"))
            elif status in ("corrected", "expression_of_concern") \
                    and e["stance"] == "supports":
                finding("warning", f"{status}_source_supporting",
                        f"source with status {status} cited as support; "
                        "check the correction/concern applies",
                        evidence_id=e["id"], source_id=sid)
        if not e.get("locator"):
            finding("warning", "evidence_without_locator",
                    "evidence has no locator (page/section/table/figure/"
                    "line) into its source", evidence_id=e["id"])

    claim_rows = []
    for c in claims:
        evs = by_claim.get(c["id"], [])
        counts = Counter(e["stance"] for e in evs)
        row = {"claim_id": c["id"], "classification":
               c.get("classification"),
               "supporting": counts["supports"],
               "contradicting": counts["contradicts"],
               "qualifying": counts["qualifies"],
               "evidence_ids": [e["id"] for e in evs],
               "source_ids": sorted({e["source_id"] for e in evs
                                     if e.get("source_id") in source_ids})}
        claim_rows.append(row)
        if not evs:
            finding("error", "unsupported_claim",
                    "claim has no evidence", claim_id=c["id"])
        elif counts["supports"] == 0 and counts["contradicts"]:
            finding("error", "only_contradicted_claim",
                    "claim's evidence only contradicts it",
                    claim_id=c["id"])
        if counts["supports"] and counts["contradicts"]:
            finding("warning", "contradictory_evidence",
                    "claim has both supporting and contradicting "
                    "evidence; resolution must be argued, not averaged",
                    claim_id=c["id"])
        if c.get("classification") in _STRONG_CLASSES \
                and counts["supports"] == 0:
            finding("error", "classification_exceeds_evidence",
                    f"classification {c['classification']} with no "
                    "supporting evidence", claim_id=c["id"])
        for target in c.get("supports_claim_ids") or []:
            if target not in claim_ids:
                finding("error", "unknown_supported_claim",
                        "supports_claim_ids references an unknown claim",
                        claim_id=c["id"], target=target)
            else:
                edges.append({"from": c["id"], "to": target,
                              "relation": "supports_claim"})

    # claim-support cycles (iterative DFS; deep graphs must not recurse)
    graph = defaultdict(list)
    for e in edges:
        if e["relation"] == "supports_claim":
            graph[e["from"]].append(e["to"])
    cycles, state = [], {}
    for start in claim_ids:
        if state.get(start, 0):
            continue
        stack = [(start, iter(graph.get(start, [])))]
        path = [start]
        state[start] = 1
        while stack:
            node, it = stack[-1]
            advanced = False
            for nxt in it:
                if state.get(nxt) == 1:
                    cycles.append(path[path.index(nxt):] + [nxt])
                elif state.get(nxt, 0) == 0:
                    state[nxt] = 1
                    path.append(nxt)
                    stack.append((nxt, iter(graph.get(nxt, []))))
                    advanced = True
                    break
            if not advanced:
                state[node] = 2
                stack.pop()
                path.pop()
    for cycle in cycles:
        finding("error", "claim_support_cycle",
                "claims support each other in a cycle; circular "
                "support is not evidence", cycle=cycle)

    nodes.sort(key=lambda n: (n["kind"], str(n["id"])))
    edges.sort(key=lambda e: (str(e["from"]), e["relation"],
                              str(e["to"])))
    findings.sort(key=lambda f: (f["severity"] != "error", f["code"],
                                 str(f.get("claim_id", "")),
                                 str(f.get("evidence_id", ""))))
    graph_doc = {"nodes": nodes, "edges": edges, "claims": claim_rows}
    return {"graph": graph_doc,
            "graph_sha256": _canonical_sha(graph_doc),
            "findings": findings,
            "error_count": sum(1 for f in findings
                               if f["severity"] == "error"),
            "warning_count": sum(1 for f in findings
                                 if f["severity"] == "warning"),
            "healthy": not any(f["severity"] == "error"
                               for f in findings),
            "counts": {"claims": len(claims), "evidence": len(evidence),
                       "sources": len(sources), "edges": len(edges)},
            "note": "Structural/provenance audit of supplied records. "
                    "It does not judge whether evidence is sound, "
                    "whether a locator really supports the claim, or "
                    "whether a source is retracted beyond the signals "
                    "recorded on it."}


# ------------------------------------------------------------------ export
def _iso(ts=None):
    return time.strftime("%Y-%m-%dT%H:%M:%SZ",
                         time.gmtime(ts if ts is not None else time.time()))


def _graph_from(params):
    if isinstance(params.get("graph"), dict) \
            and "nodes" in params["graph"]:
        return params["graph"]
    return build_claim_evidence_graph(params)["graph"]


def export_prov(params, ctx=None):
    """W3C PROV-JSON export of a claim-evidence graph + artifacts +
    activities. Claims/evidence/sources/artifacts are prov:Entity,
    activities prov:Activity, the host agent a prov:SoftwareAgent;
    caller-supplied agents keep their supplied labels only."""
    graph = _graph_from(params)
    artifacts = params.get("artifacts") or []
    activities_in = params.get("activities") or []
    entities, relations = {}, {
        "wasDerivedFrom": {}, "wasGeneratedBy": {},
        "wasAttributedTo": {}, "wasAssociatedWith": {}, "used": {}}

    def qid(kind, raw):
        return f"sia:{kind}/{raw}"

    for node in graph["nodes"]:
        attrs = {"prov:type": f"sia:{node['kind'].capitalize()}"}
        if node.get("text"):
            attrs["sia:text"] = node["text"]
        if node.get("classification"):
            attrs["sia:classification"] = node["classification"]
        if node.get("doi"):
            attrs["sia:doi"] = node["doi"]
        if node.get("title"):
            attrs["prov:label"] = node["title"]
        if node.get("retraction_status"):
            attrs["sia:retractionStatus"] = node["retraction_status"]
        if node.get("stance"):
            attrs["sia:stance"] = node["stance"]
        if node.get("locator"):
            attrs["sia:locator"] = node["locator"]
        entities[qid(node["kind"], node["id"])] = attrs
    for art in artifacts:
        name = art.get("name") or art.get("id")
        if not name:
            raise ValidationError("each artifact needs a name")
        attrs = {"prov:type": "sia:Artifact"}
        sha = art.get("sha256") or (
            hashlib.sha256(str(art["content"]).encode()).hexdigest()
            if art.get("content") is not None else None)
        if sha:
            attrs["sia:sha256"] = sha
        entities[qid("artifact", name)] = attrs
    for i, e in enumerate(graph["edges"]):
        kinds = {n["id"]: n["kind"] for n in graph["nodes"]}
        src = qid(kinds.get(e["from"], "entity"), e["from"])
        dst = qid(kinds.get(e["to"], "entity"), e["to"])
        # evidence derived from source; claim derived from evidence
        if e["relation"] == "derived_from":
            relations["wasDerivedFrom"][f"sia:deriv/{i}"] = {
                "prov:generatedEntity": src, "prov:usedEntity": dst}
        elif e["relation"] in STANCES:
            relations["wasDerivedFrom"][f"sia:deriv/{i}"] = {
                "prov:generatedEntity": dst, "prov:usedEntity": src,
                "sia:stance": e["relation"]}
    activities = {}
    for act in activities_in:
        aid = qid("activity", act.get("id") or len(activities))
        entry = {"prov:type": act.get("type") or "sia:Activity"}
        if act.get("started_at"):
            entry["prov:startTime"] = act["started_at"]
        if act.get("ended_at"):
            entry["prov:endTime"] = act["ended_at"]
        activities[aid] = entry
        relations["wasAssociatedWith"][f"sia:assoc/{len(activities)}"] = {
            "prov:activity": aid, "prov:agent": "sia:agent/host-agent"}
        for gen in act.get("generated") or []:
            relations["wasGeneratedBy"][f"sia:gen/{gen}"] = {
                "prov:entity": qid("artifact", gen), "prov:activity": aid}
        for used in act.get("used") or []:
            relations["used"][f"sia:use/{used}"] = {
                "prov:activity": aid, "prov:entity": qid("artifact", used)}
    agents = {"sia:agent/host-agent": {"prov:type": "prov:SoftwareAgent",
                                       "prov:label": "host agent"}}
    for agent in params.get("agents") or []:
        if agent.get("id"):
            agents[qid("agent", agent["id"])] = {
                "prov:type": agent.get("type") or "prov:Agent",
                **({"prov:label": agent["label"]}
                   if agent.get("label") else {})}
    doc = {"prefix": {"prov": "http://www.w3.org/ns/prov#",
                      "sia": "https://sia-research.example/ns#"},
           "entity": entities, "activity": activities, "agent": agents,
           **{k: v for k, v in relations.items() if v}}
    return {"format": "prov-json", "document": doc,
            "document_sha256": _canonical_sha(doc),
            "entity_count": len(entities),
            "activity_count": len(activities),
            "note": "W3C PROV-JSON shape. Verify with "
                    "sia.provenance.verify before relying on it."}


def export_ro_crate(params, ctx=None):
    """RO-Crate 1.1 export: root Dataset, File artifacts with sha256,
    ScholarlyArticle sources, Claim entities, evidence as CreativeWork
    linked to claim (about) and source (isBasedOn). Creators only when
    caller-supplied."""
    graph = _graph_from(params)
    artifacts = params.get("artifacts") or []
    name = params.get("name") or "Sia research workspace"
    parts, extra = [], []
    for art in artifacts:
        fname = art.get("name") or art.get("id")
        if not fname:
            raise ValidationError("each artifact needs a name")
        content = art.get("content")
        sha = art.get("sha256") or (
            hashlib.sha256(str(content).encode()).hexdigest()
            if content is not None else None)
        size = art.get("bytes") or art.get("contentSize") or (
            len(str(content).encode()) if content is not None else None)
        entry = {"@id": fname, "@type": "File"}
        if size is not None:
            entry["contentSize"] = str(size)
        if sha:
            entry["sha256"] = sha
        parts.append(entry)
    node_by_id = {n["id"]: n for n in graph["nodes"]}
    for node in graph["nodes"]:
        if node["kind"] == "source":
            entry = {"@id": f"#source-{node['id']}",
                     "@type": "ScholarlyArticle"}
            if node.get("title"):
                entry["name"] = node["title"]
            if node.get("doi"):
                entry["identifier"] = f"https://doi.org/{node['doi']}"
            extra.append(entry)
        elif node["kind"] == "claim":
            entry = {"@id": f"#claim-{node['id']}", "@type": "Claim"}
            if node.get("text"):
                entry["name"] = node["text"]
            extra.append(entry)
    for e in graph["edges"]:
        if e["relation"] in STANCES:
            ev = node_by_id.get(e["from"], {})
            entry = {"@id": f"#evidence-{e['from']}",
                     "@type": "CreativeWork",
                     "about": {"@id": f"#claim-{e['to']}"},
                     "additionalProperty": {
                         "@type": "PropertyValue", "name": "stance",
                         "value": e["relation"]}}
            if ev.get("description"):
                entry["name"] = ev["description"]
            if ev.get("locator"):
                entry["position"] = ev["locator"]
            extra.append(entry)
        elif e["relation"] == "derived_from":
            for entry in extra:
                if entry["@id"] == f"#evidence-{e['from']}":
                    entry["isBasedOn"] = {"@id": f"#source-{e['to']}"}
    root = {"@id": "./", "@type": "Dataset", "name": name,
            "datePublished": params.get("date_published") or _iso(),
            "hasPart": [{"@id": p["@id"]} for p in parts]}
    if params.get("description"):
        root["description"] = params["description"]
    if params.get("creators"):
        root["creator"] = [{"@id": f"#creator-{i}"}
                           for i in range(len(params["creators"]))]
        for i, creator in enumerate(params["creators"]):
            extra.append({"@id": f"#creator-{i}", "@type": "Person",
                          "name": creator if isinstance(creator, str)
                          else creator.get("name")})
    doc = {"@context": "https://w3id.org/ro/crate/1.1/context",
           "@graph": [
               {"@id": "ro-crate-metadata.json", "@type": "CreativeWork",
                "about": {"@id": "./"},
                "conformsTo": {"@id": "https://w3id.org/ro/crate/1.1"}},
               root, *parts, *extra]}
    return {"format": "ro-crate", "document": doc,
            "document_sha256": _canonical_sha(doc),
            "entity_count": len(doc["@graph"]),
            "note": "RO-Crate 1.1 shape. Verify with "
                    "sia.provenance.verify before relying on it."}


def export_provenance(params, ctx=None):
    fmt = str(params.get("format", "")).lower()
    if fmt in ("prov", "prov-json"):
        return export_prov(params, ctx)
    if fmt in ("ro-crate", "rocrate"):
        return export_ro_crate(params, ctx)
    raise ValidationError("format must be 'prov' or 'ro-crate'")


# ------------------------------------------------------------------ verify
def _verify_result(fmt, findings, checked):
    errors = [f for f in findings if f["severity"] == "error"]
    return {"format": fmt, "valid": not errors, "findings": findings,
            "error_count": len(errors),
            "warning_count": len(findings) - len(errors),
            "checked": checked,
            "note": "Structural/reference/hash verification only; it "
                    "does not prove authorship or that recorded "
                    "claims are true."}


def verify_prov(doc, contents=None):
    findings, checked = [], []

    def err(code, msg):
        findings.append({"severity": "error", "code": code,
                         "message": msg})

    if not isinstance(doc, dict):
        return _verify_result("prov-json",
                              [{"severity": "error", "code": "not_object",
                                "message": "document is not an object"}],
                              checked)
    prefixes = doc.get("prefix") or {}
    checked.append("prefixes")
    if prefixes.get("prov") != "http://www.w3.org/ns/prov#":
        err("bad_prov_prefix",
            "prefix.prov must be http://www.w3.org/ns/prov#")
    sections = {}
    for name in ("entity", "activity", "agent"):
        value = doc.get(name)
        if value is not None and not isinstance(value, dict):
            err(f"bad_{name}", f"{name} must be an object")
            value = {}
        sections[name] = value or {}
        checked.append(name)
    if not sections["entity"]:
        err("no_entities", "no entities recorded")
    known = set(sections["entity"]) | set(sections["activity"]) \
        | set(sections["agent"])
    relation_refs = {
        "wasDerivedFrom": ("prov:generatedEntity", "prov:usedEntity"),
        "wasGeneratedBy": ("prov:entity", "prov:activity"),
        "used": ("prov:activity", "prov:entity"),
        "wasAttributedTo": ("prov:entity", "prov:agent"),
        "wasAssociatedWith": ("prov:activity", "prov:agent"),
        "wasInformedBy": ("prov:informed", "prov:informant"),
        "specializationOf": ("prov:specificEntity", "prov:generalEntity"),
        "alternateOf": ("prov:alternate1", "prov:alternate2"),
    }
    for rel, fields in relation_refs.items():
        entries = doc.get(rel)
        if entries is None:
            continue
        checked.append(rel)
        if not isinstance(entries, dict):
            err(f"bad_{rel}", f"{rel} must be an object")
            continue
        for rid, entry in entries.items():
            if not isinstance(entry, dict):
                err("bad_relation_entry", f"{rel}/{rid} is not an object")
                continue
            for field in fields:
                target = entry.get(field)
                if target is None:
                    err("missing_relation_field",
                        f"{rel}/{rid} lacks {field}")
                elif target not in known:
                    err("dangling_reference",
                        f"{rel}/{rid} {field} -> {target} is not a "
                        "declared entity/activity/agent")
    for aid, act in sections["activity"].items():
        if isinstance(act, dict):
            for field in ("prov:startTime", "prov:endTime"):
                value = act.get(field)
                if value is not None and not isinstance(
                        value, (int, float)) and not re.match(
                        r"^\d{4}-\d{2}-\d{2}T", str(value)):
                    findings.append({
                        "severity": "warning", "code": "odd_timestamp",
                        "message": f"{aid} {field}={value!r} is not "
                                   "ISO-8601-like"})
    if contents:
        checked.append("artifact_hashes")
        for eid, attrs in sections["entity"].items():
            if not isinstance(attrs, dict):
                continue
            sha = attrs.get("sia:sha256")
            name = eid.rsplit("/", 1)[-1]
            if sha is not None and not _SHA256_RE.match(str(sha)):
                err("bad_sha256", f"{eid} sha256 is not 64 hex chars")
            elif sha and name in contents:
                actual = hashlib.sha256(
                    str(contents[name]).encode()).hexdigest()
                if actual != sha:
                    err("hash_mismatch",
                        f"{eid} content hash does not match recorded "
                        "sha256")
    return _verify_result("prov-json", findings, checked)


def verify_ro_crate(doc, contents=None):
    findings, checked = [], []

    def err(code, msg):
        findings.append({"severity": "error", "code": code,
                         "message": msg})

    if not isinstance(doc, dict):
        return _verify_result("ro-crate",
                              [{"severity": "error", "code": "not_object",
                                "message": "document is not an object"}],
                              checked)
    checked.append("context")
    context = doc.get("@context")
    context_str = json.dumps(context) if context is not None else ""
    if "w3id.org/ro/crate/1." not in context_str:
        err("bad_context", "@context must reference the RO-Crate "
                           "context (https://w3id.org/ro/crate/1.1/context)")
    graph = doc.get("@graph")
    if not isinstance(graph, list) or not graph:
        err("no_graph", "@graph must be a non-empty array")
        return _verify_result("ro-crate", findings, checked)
    checked.append("graph_ids")
    by_id = {}
    for entry in graph:
        if not isinstance(entry, dict) or not entry.get("@id"):
            err("entry_without_id", "every @graph entry needs an @id")
            continue
        if entry["@id"] in by_id:
            err("duplicate_id", f"duplicate @id {entry['@id']}")
        by_id[entry["@id"]] = entry
        if not entry.get("@type"):
            err("entry_without_type", f"{entry['@id']} has no @type")
    checked.append("metadata_descriptor")
    descriptor = by_id.get("ro-crate-metadata.json")
    if descriptor is None:
        err("no_descriptor", "missing ro-crate-metadata.json descriptor")
    else:
        conforms = (descriptor.get("conformsTo") or {}).get("@id", "")
        if not re.match(r"https://w3id\.org/ro/crate/1\.\d+$",
                        str(conforms)):
            err("bad_conforms_to",
                "descriptor conformsTo must be an RO-Crate 1.x profile")
        if (descriptor.get("about") or {}).get("@id") != "./":
            err("descriptor_not_about_root",
                "descriptor about must reference ./")
    checked.append("root_dataset")
    root = by_id.get("./")
    if root is None:
        err("no_root", "missing root Dataset entity ./")
    else:
        if root.get("@type") != "Dataset":
            err("root_not_dataset", "root ./ must be a Dataset")
        for part in root.get("hasPart") or []:
            pid = part.get("@id") if isinstance(part, dict) else None
            if pid not in by_id:
                err("dangling_has_part",
                    f"hasPart {pid} has no @graph entry")
    checked.append("references")
    for entry in graph:
        if not isinstance(entry, dict):
            continue
        for field in ("about", "isBasedOn", "creator"):
            value = entry.get(field)
            refs = value if isinstance(value, list) else [value]
            for ref in refs:
                if isinstance(ref, dict) and ref.get("@id") \
                        and ref["@id"] not in by_id \
                        and not str(ref["@id"]).startswith("http"):
                    err("dangling_reference",
                        f"{entry.get('@id')} {field} -> {ref['@id']} "
                        "is not in @graph")
    if contents is not None:
        checked.append("file_hashes")
    for entry in graph:
        if not isinstance(entry, dict) or entry.get("@type") != "File":
            continue
        sha = entry.get("sha256")
        if sha is not None and not _SHA256_RE.match(str(sha)):
            err("bad_sha256", f"{entry['@id']} sha256 is not 64 hex")
        if contents and entry["@id"] in contents:
            body = str(contents[entry["@id"]]).encode()
            if sha and hashlib.sha256(body).hexdigest() != sha:
                err("hash_mismatch",
                    f"{entry['@id']} content hash mismatch")
            size = entry.get("contentSize")
            if size is not None and str(len(body)) != str(size):
                err("size_mismatch",
                    f"{entry['@id']} contentSize {size} != actual "
                    f"{len(body)}")
    return _verify_result("ro-crate", findings, checked)


def verify_provenance(params, ctx=None):
    doc = params.get("document")
    if doc is None:
        raise ValidationError("document is required")
    contents = params.get("artifact_contents") or params.get("contents")
    fmt = str(params.get("format") or "").lower()
    if not fmt:
        fmt = "ro-crate" if isinstance(doc, dict) and "@graph" in doc \
            else "prov"
    if fmt in ("prov", "prov-json"):
        return verify_prov(doc, contents)
    if fmt in ("ro-crate", "rocrate"):
        return verify_ro_crate(doc, contents)
    raise ValidationError("format must be 'prov' or 'ro-crate'")


def register(reg, T, types):
    S, I, N, B, A, O = (types[k] for k in "SINBAO")
    T("sia.evidence.claim_graph", "evidence",
      "Build and audit a claim-evidence-source provenance graph "
      "(unsupported/contradicted claims, retracted support, cycles, "
      "orphans, missing locators)", build_claim_evidence_graph,
      {"claims": A, "evidence": A, "sources": A}, ["claims"],
      limitations=["Structural audit; does not judge evidence soundness"])
    T("sia.provenance.export", "research_integrity",
      "Export claim-evidence graph + artifacts as W3C PROV-JSON or "
      "RO-Crate 1.1", export_provenance,
      {"format": S, "claims": A, "evidence": A, "sources": A,
       "graph": O, "artifacts": A, "activities": A, "agents": A,
       "creators": A, "name": S, "description": S}, ["format"],
      limitations=["Identity/creators only when caller-supplied"])
    T("sia.provenance.verify", "research_integrity",
      "Verify a PROV-JSON or RO-Crate document: structure, reference "
      "resolution, artifact hash/size agreement",
      verify_provenance,
      {"document": O, "format": S, "artifact_contents": O},
      ["document"],
      limitations=["Integrity/structure only; not authorship or truth"])
