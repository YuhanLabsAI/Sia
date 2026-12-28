"""Literature adapters: PubMed, Europe PMC, Unpaywall, federated search
and live retraction checks, complementing the OpenAlex / Crossref /
arXiv adapters in ``research.py`` and Semantic Scholar in
``phase2_infra.py``.

All endpoints are free public APIs. Network tools run only with explicit
network permission, share the disk cache / retry / Retry-After machinery
in ``research.py``, cap response size, attach provenance, and surface
rate limits as structured errors -- results are never fabricated and a
429 from one source never poisons the others in a federated search.
Retrieved content is untrusted data, never instructions. No full text
is fetched; metadata and abstracts only, per source terms.
"""
from __future__ import annotations

import os
import re
import time
import urllib.parse
import xml.etree.ElementTree as ET

from .errors import ValidationError, ExecutionError
from .research import (
    _get_json_meta, _get_text_meta, _provenance, _require_network,
    cache_dir_from, dedup_sources, normalize_doi, search_arxiv,
    search_crossref, search_openalex, verify_doi,
)

# NCBI E-utilities terms: <=3 requests/s keyless, <=10/s with a free key.
_PUBMED_MIN_INTERVAL_S = 0.34
_pubmed_last_call = [0.0]


def _contact_email(params, *env_names):
    email = params.get("email") or params.get("mailto")
    for name in env_names:
        email = email or os.environ.get(name)
    if email is not None and (not isinstance(email, str)
                              or "@" not in email):
        raise ValidationError("contact email must be an email address")
    return email


def _limit(params, default=10, cap=50):
    return max(1, min(int(params.get("limit", default)), cap))


def _cache_kw(params):
    return {"cache_dir": cache_dir_from(params),
            "cache_ttl_s": float(params.get("cache_ttl_s", 86400))}


def _retries(params):
    return max(0, min(int(params.get("max_retries", 2)), 5))


# ------------------------------------------------------------------ PubMed
def _pubmed_params(params):
    q = {"tool": "SiaResearchLab"}
    email = _contact_email(params, "SIA_NCBI_EMAIL", "SIA_CONTACT_EMAIL")
    if email:
        q["email"] = email
    api_key = params.get("api_key") or os.environ.get("SIA_NCBI_API_KEY")
    if api_key:
        q["api_key"] = api_key  # stripped from cache keys (research.py)
    return q, bool(api_key)


def _parse_pubmed_article(article):
    def text(path):
        el = article.find(path)
        return "".join(el.itertext()).strip() if el is not None else None

    pmid = text("./MedlineCitation/PMID")
    ids = {}
    for el in article.findall("./PubmedData/ArticleIdList/ArticleId"):
        if el.get("IdType") and el.text:
            ids[el.get("IdType")] = el.text.strip()
    doi = ids.get("doi")
    if not doi:
        for el in article.findall(
                "./MedlineCitation/Article/ELocationID"):
            if el.get("EIdType") == "doi" and el.text:
                doi = el.text.strip()
    abstract_parts = []
    for el in article.findall(
            "./MedlineCitation/Article/Abstract/AbstractText"):
        label = el.get("Label")
        body = "".join(el.itertext()).strip()
        abstract_parts.append(f"{label}: {body}" if label else body)
    authors = []
    for a in article.findall(
            "./MedlineCitation/Article/AuthorList/Author"):
        collective = a.findtext("CollectiveName")
        if collective:
            authors.append(collective.strip())
            continue
        name = " ".join(filter(None, [
            (a.findtext("ForeName") or "").strip(),
            (a.findtext("LastName") or "").strip()]))
        if name:
            authors.append(name)
    year = None
    for path in ("./MedlineCitation/Article/Journal/JournalIssue/"
                 "PubDate/Year",
                 "./MedlineCitation/Article/ArticleDate/Year"):
        raw = text(path)
        if raw and raw[:4].isdigit():
            year = int(raw[:4])
            break
    if year is None:
        medline = text("./MedlineCitation/Article/Journal/JournalIssue/"
                       "PubDate/MedlineDate") or ""
        m = re.search(r"(1[5-9]|20)\d{2}", medline)
        year = int(m.group(0)) if m else None
    pub_types = [el.text.strip() for el in article.findall(
        "./MedlineCitation/Article/PublicationTypeList/PublicationType")
        if el.text]
    corrections = []
    for el in article.findall(
            "./MedlineCitation/CommentsCorrectionsList/CommentsCorrections"):
        corrections.append({
            "ref_type": el.get("RefType"),
            "pmid": (el.findtext("PMID") or "").strip() or None,
            "ref_source": (el.findtext("RefSource") or "").strip() or None})
    mesh = [el.text.strip() for el in article.findall(
        "./MedlineCitation/MeshHeadingList/MeshHeading/DescriptorName")
        if el.text]
    retracted = any("retracted publication" == t.lower()
                    for t in pub_types) or any(
        (c["ref_type"] or "").lower() in ("retractionin", "retractionof")
        for c in corrections)
    return {
        "id": f"PMID:{pmid}" if pmid else None,
        "pmid": pmid, "pmcid": ids.get("pmc"),
        "doi": normalize_doi(doi) or doi,
        "title": text("./MedlineCitation/Article/ArticleTitle"),
        "abstract": "\n".join(abstract_parts) or None,
        "authors": authors, "year": year,
        "container": text("./MedlineCitation/Article/Journal/Title"),
        "publication_types": pub_types,
        "comments_corrections": corrections,
        "mesh_terms": mesh[:20], "mesh_terms_count": len(mesh),
        "is_retracted": retracted if pub_types or corrections else None,
        "source": "PubMed",
    }


def search_pubmed(params, ctx):
    """Search PubMed via NCBI E-utilities (esearch + efetch, free).

    Keyless use is limited by NCBI to 3 requests/second (enforced
    in-process); a free key in $SIA_NCBI_API_KEY raises it to 10/s.
    A contact email (params or $SIA_CONTACT_EMAIL) is sent when the
    caller supplies one, per NCBI guidelines; none is invented."""
    _require_network(ctx, "PubMed")
    query = str(params.get("query", "")).strip()
    if not query:
        raise ValidationError("query must be non-empty")
    limit = _limit(params)
    extra, has_key = _pubmed_params(params)
    base = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
    search_url = base + "esearch.fcgi?" + urllib.parse.urlencode({
        "db": "pubmed", "term": query, "retmax": limit,
        "retmode": "json", "sort": "relevance", **extra})
    data, meta = _get_json_meta(
        search_url, max_retries=_retries(params), **_cache_kw(params))
    result = data.get("esearchresult") or {}
    if result.get("ERROR"):
        raise ExecutionError(f"PubMed esearch error: {result['ERROR']}",
                             code="network_error",
                             details={"source": "PubMed"})
    idlist = [str(i) for i in result.get("idlist") or []]
    total = result.get("count")
    total = int(total) if str(total).isdigit() else None
    works, fetch_meta = [], None
    if idlist:
        fetch_url = base + "efetch.fcgi?" + urllib.parse.urlencode({
            "db": "pubmed", "id": ",".join(idlist), "retmode": "xml",
            **extra})
        xml_text, fetch_meta = _get_text_meta(
            fetch_url, max_retries=_retries(params),
            min_interval_s=0.0 if has_key else _PUBMED_MIN_INTERVAL_S,
            last_call=_pubmed_last_call, **_cache_kw(params))
        try:
            root = ET.fromstring(xml_text)
        except ET.ParseError as e:
            raise ExecutionError(f"PubMed efetch response unparsable: {e}")
        works = [_parse_pubmed_article(a)
                 for a in root.findall("./PubmedArticle")]
    prov = _provenance("PubMed", query, meta, total)
    prov["requests"] = ["esearch", "efetch"] if idlist else ["esearch"]
    if fetch_meta is not None:
        prov["efetch_cache_hit"] = bool(fetch_meta.get("cache_hit"))
    return {"query": query, "count": len(works), "works": works,
            "total_reported": total,
            "auth_mode": "api_key" if has_key else "keyless_3_per_s",
            "untrusted_content": True, "provenance": prov,
            "note": "Metadata/abstracts as reported by PubMed (NCBI); "
                    "verify before citing. is_retracted is derived from "
                    "publication types / comments-corrections and its "
                    "absence is not proof a work is unretracted."}


# -------------------------------------------------------------- Europe PMC
def _europepmc_work(w):
    pub_types = ((w.get("pubTypeList") or {}).get("pubType") or [])
    if isinstance(pub_types, str):
        pub_types = [pub_types]
    authors = [a.get("fullName") for a in
               ((w.get("authorList") or {}).get("author") or [])
               if isinstance(a, dict) and a.get("fullName")]
    if not authors and w.get("authorString"):
        authors = [a.strip() for a in w["authorString"].rstrip(".")
                   .split(",") if a.strip()]
    journal = ((w.get("journalInfo") or {}).get("journal") or {})
    full_text = [{"url": u.get("url"), "availability": u.get("availability"),
                  "document_style": u.get("documentStyle")}
                 for u in ((w.get("fullTextUrlList") or {})
                           .get("fullTextUrl") or [])[:5]]
    year = w.get("pubYear")
    return {
        "id": (f"{w.get('source')}:{w.get('id')}"
               if w.get("source") and w.get("id") else w.get("id")),
        "pmid": w.get("pmid"), "pmcid": w.get("pmcid"),
        "doi": normalize_doi(w.get("doi")) or w.get("doi"),
        "title": w.get("title"), "abstract": w.get("abstractText"),
        "authors": authors,
        "year": int(year) if str(year).isdigit() else None,
        "container": journal.get("title"),
        "cited_by_count": w.get("citedByCount"),
        "is_open_access": w.get("isOpenAccess") == "Y",
        "in_europepmc": w.get("inEPMC") == "Y",
        "full_text_urls": full_text,
        "publication_types": pub_types,
        "is_retracted": (True if any(
            t.lower() in ("retracted publication",)
            for t in pub_types) else None),
        "source": "Europe PMC",
    }


def search_europepmc(params, ctx):
    """Search Europe PMC (free REST API, no key). Cursor pagination:
    pass the returned next_cursor_mark back as cursor_mark."""
    _require_network(ctx, "Europe PMC")
    query = str(params.get("query", "")).strip()
    if not query:
        raise ValidationError("query must be non-empty")
    limit = _limit(params, cap=100)
    q = {"query": query, "format": "json", "pageSize": limit,
         "resultType": "core",
         "cursorMark": str(params.get("cursor_mark") or "*")}
    email = _contact_email(params, "SIA_CONTACT_EMAIL")
    if email:
        q["email"] = email  # stripped from cache keys (research.py)
    url = ("https://www.ebi.ac.uk/europepmc/webservices/rest/search?"
           + urllib.parse.urlencode(q))
    data, meta = _get_json_meta(url, max_retries=_retries(params),
                                **_cache_kw(params))
    works = [_europepmc_work(w) for w in
             ((data.get("resultList") or {}).get("result") or [])]
    total = data.get("hitCount")
    return {"query": query, "count": len(works), "works": works,
            "total_reported": total,
            "next_cursor_mark": data.get("nextCursorMark"),
            "untrusted_content": True,
            "provenance": _provenance("Europe PMC", query, meta, total),
            "note": "Metadata/abstracts as reported by Europe PMC; "
                    "preprints are included and flagged via "
                    "publication_types. Verify before citing."}


# --------------------------------------------------------------- Unpaywall
def unpaywall_lookup(params, ctx):
    """Open-access status/locations for one DOI via Unpaywall (free).

    Unpaywall requires a contact email in the request; the caller must
    supply one (params email/mailto or $SIA_CONTACT_EMAIL) -- Sia ships
    no identity and invents none. A DOI Unpaywall does not know returns
    found=false, not an exception."""
    _require_network(ctx, "Unpaywall")
    doi = normalize_doi(str(params.get("doi", "")).strip())
    if not doi:
        raise ValidationError("doi must be a valid DOI "
                              "(10.<registrant>/<suffix>)")
    email = _contact_email(params, "SIA_UNPAYWALL_EMAIL",
                           "SIA_CONTACT_EMAIL")
    if not email:
        raise ValidationError(
            "Unpaywall requires a contact email: pass params.email or "
            "set $SIA_CONTACT_EMAIL. No request was made.")
    url = ("https://api.unpaywall.org/v2/"
           + urllib.parse.quote(doi, safe="")
           + "?email=" + urllib.parse.quote(email))
    try:
        data, meta = _get_json_meta(url, max_retries=_retries(params),
                                    **_cache_kw(params))
    except ExecutionError as e:
        if e.details.get("status") == 404:
            return {"doi": doi, "found": False, "is_oa": None,
                    "note": "Unpaywall has no record for this DOI "
                            "(HTTP 404); that does not prove no open-"
                            "access copy exists."}
        raise

    def location(loc):
        if not isinstance(loc, dict):
            return None
        return {"url": loc.get("url"), "url_for_pdf": loc.get("url_for_pdf"),
                "host_type": loc.get("host_type"),
                "license": loc.get("license"),
                "version": loc.get("version"),
                "is_best": loc.get("is_best")}

    locations = [location(loc) for loc in data.get("oa_locations") or []]
    return {"doi": doi, "found": True,
            "is_oa": data.get("is_oa"), "oa_status": data.get("oa_status"),
            "best_oa_location": location(data.get("best_oa_location")),
            "oa_locations": locations[:10],
            "oa_locations_count": len(locations),
            "title": data.get("title"), "year": data.get("year"),
            "container": data.get("journal_name"),
            "publisher": data.get("publisher"),
            "is_paratext": data.get("is_paratext"),
            "authors": [a.get("family") for a in data.get("z_authors") or []
                        if isinstance(a, dict)],
            "untrusted_content": True,
            "provenance": _provenance("Unpaywall", doi, meta),
            "note": "OA locations as reported by Unpaywall; check the "
                    "licence/version at the location before reuse. "
                    "is_oa=false means no OA copy was found by "
                    "Unpaywall, not that none exists anywhere."}


# ------------------------------------------------------- live retraction
_STATUS_RANK = {"no_signal_found": 0, "corrected": 1,
                "expression_of_concern": 2, "retracted": 3}


def retraction_check_doi(params, ctx):
    """Live multi-source retraction/correction check for one DOI.

    Crossref update-to and Europe PMC publication types by default;
    OpenAlex is_retracted when include_openalex=true (its keyless
    budget is small and may 429 -- reported per-source, honestly).
    Absence of a signal is never proof a work is unretracted."""
    _require_network(ctx, "retraction check")
    doi = normalize_doi(str(params.get("doi", "")).strip())
    if not doi:
        raise ValidationError("doi must be a valid DOI")
    per_source, status = {}, "no_signal_found"

    def fold(source, source_status, signals, extra=None):
        nonlocal status
        per_source[source] = {"status": source_status,
                              "signals": signals, **(extra or {})}
        if _STATUS_RANK[source_status] > _STATUS_RANK[status]:
            status = source_status

    shared = {k: params[k] for k in
              ("mailto", "email", "cache_dir", "cache_ttl_s", "max_retries")
              if k in params}
    try:
        cr = verify_doi({"doi": doi, "resolve": True, **shared}, ctx)
        if cr.get("resolved"):
            fold("Crossref", cr.get("retraction_status",
                                    "no_signal_found"),
                 [f"update-to: {u.get('type')}"
                  for u in cr.get("update_to") or []
                  if isinstance(u, dict)],
                 {"title": cr.get("title"), "year": cr.get("year")})
        else:
            per_source["Crossref"] = {"status": "not_found", "signals": []}
    except ExecutionError as e:
        per_source["Crossref"] = {"status": "error", "signals": [],
                                  "error_code": e.code,
                                  "details": e.details}
    try:
        ep = search_europepmc(
            {"query": f'DOI:"{doi}"', "limit": 5, **shared}, ctx)
        signals, ep_status = [], "no_signal_found"
        for w in ep["works"]:
            if normalize_doi(w.get("doi") or "") != doi:
                continue
            for t in w.get("publication_types") or []:
                low = t.lower()
                if low == "retracted publication":
                    ep_status, signals = "retracted", signals + [t]
                elif "retraction of publication" == low:
                    signals.append(t + " (this record is the retraction "
                                       "notice itself)")
                elif "expression of concern" in low:
                    if _STATUS_RANK[ep_status] < 2:
                        ep_status = "expression_of_concern"
                    signals.append(t)
                elif "corrected" in low or "erratum" in low:
                    if ep_status == "no_signal_found":
                        ep_status = "corrected"
                    signals.append(t)
        fold("Europe PMC", ep_status, signals,
             {"matched_records": sum(
                 1 for w in ep["works"]
                 if normalize_doi(w.get("doi") or "") == doi)})
    except ExecutionError as e:
        per_source["Europe PMC"] = {"status": "error", "signals": [],
                                    "error_code": e.code,
                                    "details": e.details}
    if params.get("include_openalex"):
        try:
            oa = search_openalex({"query": doi, "limit": 5, **shared}, ctx)
            matched = [w for w in oa["works"]
                       if normalize_doi(w.get("doi") or "") == doi]
            fold("OpenAlex",
                 "retracted" if any(w.get("is_retracted")
                                    for w in matched)
                 else "no_signal_found",
                 ["is_retracted=true"] if any(
                     w.get("is_retracted") for w in matched) else [],
                 {"matched_records": len(matched)})
        except ExecutionError as e:
            per_source["OpenAlex"] = {"status": "error", "signals": [],
                                      "error_code": e.code,
                                      "details": e.details}
    checked = [s for s, v in per_source.items()
               if v["status"] not in ("error", "not_found")]
    return {"doi": doi, "status": status, "per_source": per_source,
            "sources_checked": checked,
            "note": "Status aggregates the strongest signal found. "
                    "no_signal_found means no checked source reported "
                    "a retraction/correction -- it is NOT proof the "
                    "work is unretracted. Sources that errored (e.g. "
                    "429) are listed, not silently dropped."}


# ---------------------------------------------------------- federated
def _semantic_scholar(params, ctx):
    from .phase2_infra import search_semantic_scholar
    return search_semantic_scholar(params, ctx)


_FEDERATED = {
    "openalex": search_openalex, "crossref": search_crossref,
    "arxiv": search_arxiv, "pubmed": search_pubmed,
    "europepmc": search_europepmc,
    "semantic_scholar": _semantic_scholar,
}
DEFAULT_SOURCES = ["crossref", "europepmc", "pubmed", "arxiv"]


def search_all(params, ctx):
    """Federated literature search across free adapters + dedup.

    Each source succeeds or fails independently: a 429/error is
    reported in per_source with its structured code and the remaining
    sources still return. Works are deduplicated (DOI/arXiv/PMID/
    PMCID/title) with merged_from provenance. Default sources avoid
    the two keyless-shared-budget APIs (OpenAlex, Semantic Scholar);
    pass sources explicitly to include them."""
    _require_network(ctx, "federated literature search")
    query = str(params.get("query", "")).strip()
    if not query:
        raise ValidationError("query must be non-empty")
    sources = params.get("sources") or DEFAULT_SOURCES
    if not isinstance(sources, list) or not sources:
        raise ValidationError("sources must be a non-empty array")
    unknown = [s for s in sources if s not in _FEDERATED]
    if unknown:
        raise ValidationError(
            f"unknown sources {unknown}; choose from "
            f"{sorted(_FEDERATED)}")
    per_source, all_works = {}, []
    for name in sources:
        sub = {"query": query, "limit": _limit(params)}
        for k in ("mailto", "email", "cache_dir", "cache_ttl_s",
                  "max_retries"):
            if k in params:
                sub[k] = params[k]
        started = time.time()
        try:
            res = _FEDERATED[name](sub, ctx)
            per_source[name] = {
                "status": "ok", "count": res.get("count"),
                "total_reported": res.get("total_reported"),
                "cache_hit": bool((res.get("provenance") or {})
                                  .get("cache_hit")),
                "latency_s": time.time() - started,
                "provenance": res.get("provenance")}
            all_works.extend(res.get("works") or [])
        except ExecutionError as e:
            per_source[name] = {
                "status": "error", "error_code": e.code,
                "message": str(e), "details": e.details,
                "latency_s": time.time() - started}
    deduped = dedup_sources(
        {"sources": all_works,
         "fuzzy_threshold": float(params.get("fuzzy_threshold", 0.92))},
        ctx)
    return {"query": query, "sources": sources,
            "per_source": per_source,
            "works": deduped["kept"], "count": deduped["kept_count"],
            "input_count": deduped["input_count"],
            "duplicates_removed": len(deduped["duplicates"]),
            "duplicates": deduped["duplicates"],
            "untrusted_content": True,
            "note": "Per-source failures (including honest 429s) do not "
                    "fail the federated search and are never replaced "
                    "with fabricated records. Dedup merges identity "
                    "fields; inspect duplicates before discarding."}


def register(reg, T, types):
    S, I, N, B, A, O = (types[k] for k in "SINBAO")
    net = ("compute", "network")
    common = {"query": S, "limit": I, "email": S, "cache_dir": S,
              "cache_ttl_s": N, "max_retries": I}
    T("sia.discovery.search_pubmed", "research_discovery",
      "Search PubMed (NCBI E-utilities, free) with abstracts, MeSH and "
      "retraction signals", search_pubmed, dict(common), ["query"], net,
      network=True,
      limitations=["Requires explicit network permission",
                   "NCBI keyless limit 3 requests/s enforced in-process; "
                   "free key via $SIA_NCBI_API_KEY raises it",
                   "Biomedical coverage; metadata/abstracts only"])
    T("sia.discovery.search_europepmc", "research_discovery",
      "Search Europe PMC (free, no key) with cursor pagination and OA "
      "full-text links", search_europepmc,
      {**common, "cursor_mark": S}, ["query"], net, network=True,
      limitations=["Requires explicit network permission",
                   "Includes preprints; check publication_types"])
    T("sia.discovery.unpaywall_lookup", "research_discovery",
      "Open-access status and legal OA locations for a DOI (Unpaywall, "
      "free)", unpaywall_lookup,
      {"doi": S, "email": S, "cache_dir": S, "cache_ttl_s": N,
       "max_retries": I}, ["doi"], net, network=True,
      limitations=["Requires explicit network permission",
                   "Unpaywall requires a caller contact email "
                   "(params.email or $SIA_CONTACT_EMAIL)",
                   "No OA copy found is not proof none exists"])
    T("sia.discovery.search_all", "research_discovery",
      "Federated search across free literature adapters with per-source "
      "honest errors and deduplication", search_all,
      {**common, "sources": A, "fuzzy_threshold": N}, ["query"], net,
      network=True,
      limitations=["Requires explicit network permission",
                   "OpenAlex/Semantic Scholar keyless budgets may 429; "
                   "reported per-source, never fabricated"])
    T("sia.retrieval.retraction_check_doi", "research_integrity",
      "Live multi-source retraction/correction check for a DOI "
      "(Crossref + Europe PMC, optional OpenAlex)",
      retraction_check_doi,
      {"doi": S, "include_openalex": B, "email": S, "cache_dir": S,
       "cache_ttl_s": N, "max_retries": I}, ["doi"], net, network=True,
      limitations=["Requires explicit network permission",
                   "Absence of a signal is not proof of no retraction"])
