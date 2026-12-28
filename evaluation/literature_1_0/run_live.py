"""Live validation of Sia 1.0 literature adapters against free public
endpoints. One attempt per source (max_retries=0 for the shared-budget
APIs), honest structured errors recorded verbatim. No paid services,
no invented contact identity: Unpaywall is only called when the
operator supplies $SIA_CONTACT_EMAIL."""
import json, os, sys, tempfile, time
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "..", "src"))
from sia import SiaLab
from sia.errors import ExecutionError

lab = SiaLab(network_allowed=True)
results = {}

def run(name, tool, params):
    started = time.time()
    try:
        out = lab.invoke(tool, params)["result"]
        works = out.get("works") or []
        results[name] = {
            "status": "ok", "latency_s": round(time.time() - started, 3),
            "count": out.get("count"), "total_reported": out.get("total_reported"),
            "first_title": works[0].get("title") if works else None,
            "first_doi": works[0].get("doi") if works else None,
            "cache_hit": (out.get("provenance") or {}).get("cache_hit"),
            "per_source": {k: {"status": v.get("status"),
                               "error_code": v.get("error_code"),
                               "count": v.get("count")}
                           for k, v in (out.get("per_source") or {}).items()},
            "retraction_status": out.get("status") if "retraction" in name else None,
            "found": out.get("found"), "is_oa": out.get("is_oa"),
        }
    except ExecutionError as e:
        results[name] = {"status": "error", "error_code": e.code,
                         "message": str(e), "details": e.details,
                         "latency_s": round(time.time() - started, 3)}
    print(name, json.dumps(results[name])[:300])

cache = tempfile.mkdtemp(prefix="sia-lit-live-")
run("pubmed", "sia.discovery.search_pubmed",
    {"query": "BCG vaccine tuberculosis", "limit": 2, "cache_dir": cache})
run("europepmc", "sia.discovery.search_europepmc",
    {"query": "BCG vaccine tuberculosis", "limit": 2, "cache_dir": cache})
run("crossref", "sia.discovery.search_crossref",
    {"query": "attention is all you need", "limit": 2, "cache_dir": cache})
run("crossref_cache_replay", "sia.discovery.search_crossref",
    {"query": "attention is all you need", "limit": 2, "cache_dir": cache})
run("arxiv", "sia.discovery.search_arxiv",
    {"query": "attention is all you need", "limit": 2, "cache_dir": cache})
run("openalex_keyless", "sia.discovery.search_openalex",
    {"query": "attention is all you need", "limit": 2, "max_retries": 0})
run("semantic_scholar_keyless", "sia.discovery.search_semantic_scholar",
    {"query": "attention is all you need", "limit": 2, "max_retries": 0})
if os.environ.get("SIA_CONTACT_EMAIL"):
    run("unpaywall", "sia.discovery.unpaywall_lookup",
        {"doi": "10.1001/jama.1994.03510330076038", "cache_dir": cache})
else:
    results["unpaywall"] = {"status": "not_run",
        "reason": "Unpaywall requires a caller contact email; none "
                  "configured ($SIA_CONTACT_EMAIL) and none invented."}
    print("unpaywall not_run (no contact email configured)")
run("retraction_doi_wakefield", "sia.retrieval.retraction_check_doi",
    {"doi": "10.1016/S0140-6736(97)11096-0", "cache_dir": cache})
run("search_all_default", "sia.discovery.search_all",
    {"query": "BCG vaccine tuberculosis", "limit": 2, "cache_dir": cache})

out_path = os.path.join(os.path.dirname(__file__), "LIVE_RESULTS.json")
with open(out_path, "w") as fh:
    json.dump({"date_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
               "results": results}, fh, indent=2, default=str)
print("wrote", out_path)
