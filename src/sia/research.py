"""Discovery, knowledge, evidence and reasoning-support tools.

Network adapters (OpenAlex / Crossref / arXiv) run only when the caller
explicitly enables network in the context. Retrieved content is untrusted
data: it is returned as data, never as instructions.
"""
from __future__ import annotations

import json
import math
import os
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from collections import Counter, defaultdict, deque

from .errors import ValidationError, NetworkDisabled, ExecutionError

_UA = {"User-Agent": "SiaResearchLab/1.0 (agent-operated research toolkit)"}


def _require_network(ctx, source):
    if not getattr(ctx, "network_allowed", False):
        raise NetworkDisabled(
            f"{source} adapter requires explicit network permission. "
            "Re-invoke with network enabled in the execution context; "
            "no request was made and no results were fabricated.")


def _retry_after_s(headers):
    """Parse a Retry-After header (delta-seconds form); None if absent/bad."""
    raw = headers.get("Retry-After") if headers else None
    if raw is None:
        return None
    try:
        return max(0.0, float(raw))
    except (TypeError, ValueError):
        return None


def _get_json(url, timeout=20, max_retries=2, sleep=None):
    """GET JSON, retrying HTTP 429/5xx with Retry-After / exponential
    backoff (mirrors phase2_infra._fetch_json policy). Live validation
    2026-12-28 found OpenAlex returning persistent 429 without a
    polite-pool identity; exhausted retries surface as a structured
    rate_limited error, never fabricated results. A server wait longer
    than 10s is surfaced instead of blocking the tool call."""
    attempts = []
    for attempt in range(max_retries + 1):
        req = urllib.request.Request(url, headers=_UA)
        try:
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return json.loads(r.read().decode("utf-8", "replace"))
        except urllib.error.HTTPError as e:
            retry_after = _retry_after_s(e.headers)
            attempts.append({"attempt": attempt, "status": e.code,
                             "retry_after": retry_after})
            retryable = e.code in (429, 500, 502, 503, 504)
            if not retryable or attempt >= max_retries:
                code = "rate_limited" if e.code == 429 else "network_error"
                raise ExecutionError(
                    f"request failed with HTTP {e.code} after "
                    f"{attempt + 1} attempt(s)", code=code,
                    details={"status": e.code, "retry_after": retry_after,
                             "attempts": attempts,
                             "url_host": urllib.parse.urlparse(url).netloc})
            wait = retry_after if retry_after is not None \
                else min(1.0 * (2 ** attempt), 30.0)
            if wait > 10:
                raise ExecutionError(
                    f"rate limited; server asked to wait {wait}s",
                    code="rate_limited",
                    details={"status": e.code, "retry_after": retry_after,
                             "attempts": attempts})
            (sleep or time.sleep)(wait)
        except Exception as e:
            raise ExecutionError(f"request failed: {e}",
                                 code="network_error",
                                 details={"attempts": attempts,
                                          "error_type": type(e).__name__})
    raise ExecutionError("request failed", code="network_error")


def _get_text(url, timeout=20):
    req = urllib.request.Request(url, headers=_UA)
    try:
        with urllib.request.urlopen(req, timeout=timeout) as r:
            return r.read().decode("utf-8", "replace")
    except Exception as e:
        raise ExecutionError(f"request failed: {e}", code="network_error")


def search_openalex(params, ctx):
    _require_network(ctx, "OpenAlex")
    q = urllib.parse.quote(params["query"])
    limit = min(int(params.get("limit", 10)), 50)
    # Polite pool: OpenAlex asks API users to identify themselves with a
    # contact email via the mailto parameter; unidentified traffic is
    # rate-limited first (persistent HTTP 429 in live validation
    # 2026-12-28, LIVE_NETWORK_VALIDATION.json). The address comes from
    # the caller (params["mailto"]) or SIA_OPENALEX_MAILTO; Sia ships no
    # default identity and never invents one.
    mailto = params.get("mailto") or os.environ.get("SIA_OPENALEX_MAILTO")
    url = f"https://api.openalex.org/works?search={q}&per-page={limit}"
    if mailto:
        if not isinstance(mailto, str) or "@" not in mailto:
            raise ValidationError(
                "mailto must be a contact email address for the "
                "OpenAlex polite pool")
        url += "&mailto=" + urllib.parse.quote(mailto)
    data = _get_json(url)
    works = []
    for w in data.get("results", []):
        works.append({
            "id": w.get("id"), "doi": w.get("doi"),
            "title": w.get("display_name"),
            "year": w.get("publication_year"),
            "cited_by_count": w.get("cited_by_count"),
            "authors": [a.get("author", {}).get("display_name")
                        for a in w.get("authorships", [])],
            "source": "OpenAlex",
        })
    return {"query": params["query"], "count": len(works), "works": works,
            "polite_pool": bool(mailto),
            "untrusted_content": True,
            "note": "Metadata as reported by OpenAlex; verify before citing."}


def search_crossref(params, ctx):
    _require_network(ctx, "Crossref")
    q = urllib.parse.quote(params["query"])
    limit = min(int(params.get("limit", 10)), 50)
    data = _get_json(
        f"https://api.crossref.org/works?query={q}&rows={limit}")
    items = []
    for it in data.get("message", {}).get("items", []):
        items.append({
            "doi": it.get("DOI"),
            "title": (it.get("title") or [None])[0],
            "year": ((it.get("issued", {}).get("date-parts") or [[None]])[0][0]),
            "type": it.get("type"),
            "authors": [" ".join(filter(None, [a.get("given"), a.get("family")]))
                        for a in it.get("author", [])],
            "source": "Crossref",
        })
    return {"query": params["query"], "count": len(items), "works": items,
            "untrusted_content": True}


def search_arxiv(params, ctx):
    _require_network(ctx, "arXiv")
    q = urllib.parse.quote(params["query"])
    limit = min(int(params.get("limit", 10)), 50)
    text = _get_text(
        "http://export.arxiv.org/api/query?search_query=all:"
        f"{q}&start=0&max_results={limit}")
    ns = {"a": "http://www.w3.org/2005/Atom"}
    try:
        root = ET.fromstring(text)
    except ET.ParseError as e:
        raise ExecutionError(f"arXiv response unparsable: {e}")
    works = []
    for entry in root.findall("a:entry", ns):
        works.append({
            "id": entry.findtext("a:id", namespaces=ns),
            "title": (entry.findtext("a:title", namespaces=ns) or "").strip(),
            "published": entry.findtext("a:published", namespaces=ns),
            "authors": [a.findtext("a:name", namespaces=ns)
                        for a in entry.findall("a:author", ns)],
            "source": "arXiv",
            "note": "Preprint; not necessarily peer reviewed.",
        })
    return {"query": params["query"], "count": len(works), "works": works,
            "untrusted_content": True}


def verify_doi(params, ctx):
    doi = params["doi"].strip()
    m = re.match(r"^(?:https?://doi\.org/)?(10\.\d{4,9}/\S+)$", doi)
    if not m:
        return {"doi": doi, "format_valid": False, "resolved": None,
                "note": "DOI syntax invalid (expected 10.<registrant>/<suffix>)."}
    clean = m.group(1)
    out = {"doi": clean, "format_valid": True, "resolved": None}
    if params.get("resolve"):
        _require_network(ctx, "Crossref DOI resolution")
        data = _get_json(
            "https://api.crossref.org/works/" + urllib.parse.quote(clean, safe=""))
        msg = data.get("message", {})
        out["resolved"] = True
        out["title"] = (msg.get("title") or [None])[0]
        out["type"] = msg.get("type")
        out["update_to"] = msg.get("update-to")  # retraction/correction signals
    return out


# ---------- local literature processing ----------
def _norm_title(t):
    return re.sub(r"[^a-z0-9 ]", "", (t or "").lower()).split()


def dedup_sources(params, ctx):
    sources = params["sources"]
    seen_doi, seen_title, kept, dupes = {}, {}, [], []
    for s in sources:
        doi = (s.get("doi") or "").lower().replace("https://doi.org/", "")
        title_key = " ".join(_norm_title(s.get("title")))
        if doi and doi in seen_doi:
            dupes.append({"source": s, "duplicate_of": seen_doi[doi],
                          "reason": "same DOI"})
        elif title_key and title_key in seen_title:
            dupes.append({"source": s, "duplicate_of": seen_title[title_key],
                          "reason": "same normalized title"})
        else:
            kept.append(s)
            if doi:
                seen_doi[doi] = s.get("id") or doi
            if title_key:
                seen_title[title_key] = s.get("id") or title_key
    return {"kept": kept, "duplicates": dupes,
            "input_count": len(sources), "kept_count": len(kept)}


def tfidf_search(params, ctx):
    """Lexical TF-IDF ranking over a local corpus (real computation, no model)."""
    docs = params["documents"]  # [{id, text}]
    query = _norm_title(params["query"])
    if not query:
        raise ValidationError("empty query")
    tokenized = [_norm_title(d.get("text", "")) for d in docs]
    df = Counter()
    for toks in tokenized:
        df.update(set(toks))
    n = len(docs)
    scored = []
    for d, toks in zip(docs, tokenized):
        tf = Counter(toks)
        score = 0.0
        for term in query:
            if tf[term]:
                idf = math.log((n + 1) / (df[term] + 1)) + 1
                score += (tf[term] / max(1, len(toks))) * idf
        scored.append({"id": d.get("id"), "score": score})
    scored.sort(key=lambda z: -z["score"])
    return {"ranked": scored[:int(params.get("top_k", 10))],
            "method": "TF-IDF lexical ranking",
            "note": "Lexical, not semantic embedding search; no paid model required."}


def citation_traversal(params, ctx):
    """BFS over a citation graph: edges [{from, to}] meaning from cites to."""
    edges = params["edges"]; start = params["start"]
    direction = params.get("direction", "references")
    max_depth = int(params.get("max_depth", 3))
    adj = defaultdict(list)
    for e in edges:
        if direction == "references":
            adj[e["from"]].append(e["to"])
        else:
            adj[e["to"]].append(e["from"])
    seen = {start: 0}
    queue = deque([start])
    while queue:
        node = queue.popleft()
        if seen[node] >= max_depth:
            continue
        for nxt in adj[node]:
            if nxt not in seen:
                seen[nxt] = seen[node] + 1
                queue.append(nxt)
    return {"start": start, "direction": direction,
            "reached": [{"id": k, "depth": v} for k, v in
                        sorted(seen.items(), key=lambda kv: kv[1])],
            "count": len(seen)}


def citation_metrics(params, ctx):
    papers = params["papers"]  # [{id, citations, year?}]
    cites = sorted((p.get("citations", 0) for p in papers), reverse=True)
    h = 0
    for i, c in enumerate(cites, 1):
        if c >= i:
            h = i
    return {"paper_count": len(papers), "total_citations": sum(cites),
            "h_index": h, "i10_index": sum(1 for c in cites if c >= 10),
            "note": "Metrics describe citation counts only, not quality."}


def gap_analysis(params, ctx):
    """Keyword co-occurrence: pairs never/rarely studied together are
    candidate gaps — candidates, not proven gaps."""
    docs = params["documents"]  # [{id, keywords:[...]}]
    kw_counts = Counter()
    pair_counts = Counter()
    for d in docs:
        kws = sorted(set(k.lower() for k in d.get("keywords", [])))
        kw_counts.update(kws)
        for i in range(len(kws)):
            for j in range(i + 1, len(kws)):
                pair_counts[(kws[i], kws[j])] += 1
    keywords = [k for k, c in kw_counts.items() if c >= int(params.get("min_keyword_docs", 2))]
    absent = []
    for i in range(len(keywords)):
        for j in range(i + 1, len(keywords)):
            pair = tuple(sorted((keywords[i], keywords[j])))
            if pair_counts[pair] == 0:
                absent.append({"pair": list(pair),
                               "docs_a": kw_counts[pair[0]],
                               "docs_b": kw_counts[pair[1]]})
    return {"keyword_counts": dict(kw_counts),
            "cooccurrence": {f"{a} + {b}": c for (a, b), c in pair_counts.items()},
            "absent_pairs": absent,
            "note": "Absent co-occurrence in this corpus suggests candidate gaps; absence in a limited corpus does not prove a field-level gap."}


def prisma_screening(params, ctx):
    identified = int(params["identified"])
    duplicates = int(params.get("duplicates_removed", 0))
    screened_excluded = int(params.get("excluded_title_abstract", 0))
    fulltext_excluded = int(params.get("excluded_full_text", 0))
    screened = identified - duplicates
    fulltext = screened - screened_excluded
    included = fulltext - fulltext_excluded
    if min(screened, fulltext, included) < 0:
        raise ValidationError("PRISMA counts are inconsistent (negative stage)")
    return {"identified": identified, "duplicates_removed": duplicates,
            "screened": screened,
            "excluded_title_abstract": screened_excluded,
            "full_text_assessed": fulltext,
            "excluded_full_text": fulltext_excluded,
            "included": included, "standard": "PRISMA 2020 flow counts"}


def chronology(params, ctx):
    works = params["works"]
    dated = [w for w in works if w.get("year")]
    dated.sort(key=lambda w: w["year"])
    by_decade = Counter((w["year"] // 10) * 10 for w in dated)
    return {"ordered": dated, "undated_count": len(works) - len(dated),
            "by_decade": {str(k): v for k, v in sorted(by_decade.items())}}


# ---------- knowledge graph / evidence ----------
class KnowledgeStore:
    """In-memory structured store; persist via workspace export."""

    CLAIM_CLASSES = ("verified_fact", "reported_finding", "assumption",
                     "hypothesis", "inference", "unverified_claim",
                     "contradictory_evidence", "experimentally_supported")

    def __init__(self):
        self.nodes = {}
        self.edges = []
        self.claims = {}
        self.evidence = {}
        self.hypotheses = {}

    def add_node(self, node_id, kind, label, **attrs):
        self.nodes[node_id] = {"id": node_id, "kind": kind, "label": label,
                               **attrs}
        return self.nodes[node_id]

    def add_edge(self, src, dst, relation):
        if src not in self.nodes or dst not in self.nodes:
            raise ValidationError("both edge endpoints must exist")
        e = {"from": src, "to": dst, "relation": relation}
        self.edges.append(e)
        return e

    def neighbors(self, node_id, relation=None):
        out = []
        for e in self.edges:
            if e["from"] == node_id and (relation is None or e["relation"] == relation):
                out.append({"id": e["to"], "relation": e["relation"],
                            "direction": "out"})
            if e["to"] == node_id and (relation is None or e["relation"] == relation):
                out.append({"id": e["from"], "relation": e["relation"],
                            "direction": "in"})
        return out

    def shortest_path(self, src, dst):
        adj = defaultdict(list)
        for e in self.edges:
            adj[e["from"]].append(e["to"]); adj[e["to"]].append(e["from"])
        prev = {src: None}; queue = deque([src])
        while queue:
            node = queue.popleft()
            if node == dst:
                break
            for nxt in adj[node]:
                if nxt not in prev:
                    prev[nxt] = node; queue.append(nxt)
        if dst not in prev:
            return None
        path = []; node = dst
        while node is not None:
            path.append(node); node = prev[node]
        return list(reversed(path))

    def add_claim(self, claim_id, text, classification, source_ids=None):
        if classification not in self.CLAIM_CLASSES:
            raise ValidationError(
                f"classification must be one of {self.CLAIM_CLASSES}")
        self.claims[claim_id] = {
            "id": claim_id, "text": text, "classification": classification,
            "source_ids": source_ids or [], "evidence_ids": []}
        return self.claims[claim_id]

    def add_evidence(self, evidence_id, claim_id, stance, description,
                     source_id=None, locator=None, limitations=None):
        if claim_id not in self.claims:
            raise ValidationError(f"unknown claim {claim_id}")
        if stance not in ("supports", "contradicts", "qualifies"):
            raise ValidationError("stance must be supports/contradicts/qualifies")
        ev = {"id": evidence_id, "claim_id": claim_id, "stance": stance,
              "description": description, "source_id": source_id,
              "locator": locator, "limitations": limitations or []}
        self.evidence[evidence_id] = ev
        self.claims[claim_id]["evidence_ids"].append(evidence_id)
        return ev

    def claim_report(self, claim_id):
        if claim_id not in self.claims:
            raise ValidationError(f"unknown claim {claim_id}")
        c = self.claims[claim_id]
        evs = [self.evidence[i] for i in c["evidence_ids"]]
        return {**c, "evidence": evs,
                "supporting": sum(1 for e in evs if e["stance"] == "supports"),
                "contradicting": sum(1 for e in evs if e["stance"] == "contradicts"),
                "unsupported": len(evs) == 0}

    def to_dict(self):
        return {"nodes": self.nodes, "edges": self.edges,
                "claims": self.claims, "evidence": self.evidence,
                "hypotheses": self.hypotheses}

    @classmethod
    def from_dict(cls, d):
        s = cls()
        s.nodes = d.get("nodes", {}); s.edges = d.get("edges", [])
        s.claims = d.get("claims", {}); s.evidence = d.get("evidence", {})
        s.hypotheses = d.get("hypotheses", {})
        return s


def _store(ctx):
    lab = getattr(ctx, "lab", None)
    if lab is None:
        raise ExecutionError("knowledge tools require a SiaLab context")
    return lab.knowledge


def kg_add_node(params, ctx):
    return {"node": _store(ctx).add_node(params["id"], params["kind"],
                                         params["label"],
                                         **params.get("attributes", {}))}


def kg_add_edge(params, ctx):
    return {"edge": _store(ctx).add_edge(params["from"], params["to"],
                                         params["relation"])}


def kg_query(params, ctx):
    store = _store(ctx)
    if "path_from" in params:
        path = store.shortest_path(params["path_from"], params["path_to"])
        return {"path": path, "connected": path is not None}
    node = params["node"]
    if node not in store.nodes:
        raise ValidationError(f"unknown node {node}")
    return {"node": store.nodes[node],
            "neighbors": store.neighbors(node, params.get("relation"))}


def claim_add(params, ctx):
    return {"claim": _store(ctx).add_claim(
        params["id"], params["text"], params["classification"],
        params.get("source_ids"))}


def evidence_add(params, ctx):
    return {"evidence": _store(ctx).add_evidence(
        params["id"], params["claim_id"], params["stance"],
        params["description"], params.get("source_id"),
        params.get("locator"), params.get("limitations"))}


def claim_report(params, ctx):
    return _store(ctx).claim_report(params["claim_id"])


def contradiction_scan(params, ctx):
    store = _store(ctx)
    out = []
    for cid in store.claims:
        rep = store.claim_report(cid)
        if rep["supporting"] and rep["contradicting"]:
            out.append({"claim_id": cid, "text": rep["text"],
                        "supporting": rep["supporting"],
                        "contradicting": rep["contradicting"]})
    # polarity check on supplied claim pairs
    neg = ("not ", "no ", "never", "fails", "does not", "cannot")
    pairs = []
    claims = params.get("claims", [])
    for i in range(len(claims)):
        for j in range(i + 1, len(claims)):
            a, b = claims[i].lower(), claims[j].lower()
            shared = set(_norm_title(a)) & set(_norm_title(b))
            if len(shared) >= 3 and (any(n in a for n in neg) !=
                                     any(n in b for n in neg)):
                pairs.append({"a": claims[i], "b": claims[j],
                              "shared_terms": sorted(shared),
                              "signal": "shared terms with opposite negation polarity"})
    return {"claims_with_conflicting_evidence": out,
            "polarity_candidate_pairs": pairs,
            "note": "Polarity heuristic flags candidates for host-agent judgment; it does not prove contradiction."}


def extractive_synthesis(params, ctx):
    """Extractive synthesis: rank sentences by term centrality. No generation."""
    docs = params["documents"]  # [{id, text}]
    sentences = []
    for d in docs:
        for s in re.split(r"(?<=[.!?])\s+", d.get("text", "")):
            s = s.strip()
            if len(s) > 20:
                sentences.append({"source_id": d.get("id"), "sentence": s})
    if not sentences:
        raise ValidationError("no sentences found in documents")
    df = Counter()
    for s in sentences:
        df.update(set(_norm_title(s["sentence"])))
    for s in sentences:
        toks = _norm_title(s["sentence"])
        s["score"] = sum(df[t] for t in set(toks)) / max(1, len(set(toks)))
    sentences.sort(key=lambda z: -z["score"])
    top = sentences[:int(params.get("top_k", 5))]
    return {"extracts": top, "method": "extractive term-centrality ranking",
            "note": "Verbatim extracts with source ids; interpretation remains the host agent's."}


def hypothesis_register(params, ctx):
    store = _store(ctx)
    h = {"id": params["id"], "statement": params["statement"],
         "predictions": params.get("predictions", []),
         "falsification_criteria": params.get("falsification_criteria", []),
         "status": params.get("status", "proposed"),
         "alternative_explanations": params.get("alternative_explanations", [])}
    if h["status"] not in ("proposed", "testing", "supported", "refuted",
                           "inconclusive"):
        raise ValidationError("invalid hypothesis status")
    store.hypotheses[h["id"]] = h
    return {"hypothesis": h,
            "testable": bool(h["predictions"] and h["falsification_criteria"]),
            "note": "A hypothesis without predictions and falsification criteria is flagged not testable."}


def first_principles(params, ctx):
    """Structured decomposition scaffold filled by the host agent's inputs;
    the tool checks completeness, it does not invent the decomposition."""
    components = params["components"]  # [{name, known, assumed, unknown}]
    rows = []
    for c in components:
        rows.append({
            "name": c["name"],
            "known": c.get("known", []), "assumed": c.get("assumed", []),
            "unknown": c.get("unknown", []),
            "assumption_load": len(c.get("assumed", [])),
            "has_unknowns": bool(c.get("unknown")),
        })
    return {"question": params["question"], "components": rows,
            "total_assumptions": sum(r["assumption_load"] for r in rows),
            "components_with_unknowns": [r["name"] for r in rows if r["has_unknowns"]],
            "note": "Structure and completeness check only; scientific content is the host agent's."}


def cross_domain_map(params, ctx):
    """Map concepts between domains via shared structural keywords (Jaccard)."""
    a = params["domain_a"]  # [{concept, keywords}]
    b = params["domain_b"]
    mappings = []
    for ca in a:
        ka = set(k.lower() for k in ca.get("keywords", []))
        for cb in b:
            kb = set(k.lower() for k in cb.get("keywords", []))
            if not ka or not kb:
                continue
            j = len(ka & kb) / len(ka | kb)
            if j > 0:
                mappings.append({"a": ca["concept"], "b": cb["concept"],
                                 "jaccard": j,
                                 "shared": sorted(ka & kb)})
    mappings.sort(key=lambda z: -z["jaccard"])
    return {"mappings": mappings[:int(params.get("top_k", 10))],
            "method": "keyword Jaccard similarity",
            "note": "Structural analogy candidates; validity must be argued scientifically by the host agent."}
