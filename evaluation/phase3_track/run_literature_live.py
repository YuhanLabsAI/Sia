#!/usr/bin/env python3
"""Phase III live literature adapter validation. Free public APIs only,
one attempt per adapter (max_retries=0 where supported) to avoid
hammering shared pools, >=3.2 s spacing, limit=2. Cache behaviour is
tested on whichever adapter succeeds. Outcomes recorded as observed;
a 429 is a result, not something to retry around."""
import json
import os
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.abspath(os.path.join(HERE, "..", ".."))
sys.path.insert(0, os.path.join(ROOT, "src"))
from sia import SiaLab  # noqa: E402

QUERY = "attention is all you need"


def main():
    lab = SiaLab(root=ROOT)
    cache_dir = tempfile.mkdtemp(prefix="sia-litcache-")
    out = {"generated_at_iso": time.strftime("%Y-%m-%dT%H:%M:%SZ",
                                             time.gmtime()),
           "query": QUERY, "results": [],
           "api_keys_present_in_env": {
               k: bool(os.environ.get(k)) for k in
               ("SIA_OPENALEX_API_KEY", "SIA_SEMANTIC_SCHOLAR_API_KEY",
                "SIA_CROSSREF_MAILTO", "SIA_OPENALEX_MAILTO")}}
    calls = [
        ("openalex", "sia.discovery.search_openalex",
         {"query": QUERY, "limit": 2, "max_retries": 0,
          "cache_dir": cache_dir}),
        ("crossref", "sia.discovery.search_crossref",
         {"query": QUERY, "limit": 2, "max_retries": 0,
          "cache_dir": cache_dir}),
        ("arxiv", "sia.discovery.search_arxiv",
         {"query": QUERY, "limit": 2, "cache_dir": cache_dir}),
        ("semantic_scholar", "sia.discovery.search_semantic_scholar",
         {"query": QUERY, "limit": 2, "max_retries": 0,
          "cache_dir": cache_dir}),
        ("verify_doi_colditz1994", "sia.fact.verify_doi",
         {"doi": "10.1001/jama.1994.03510330076038", "resolve": True,
          "expected_title": "Efficacy of BCG vaccine in the prevention "
                            "of tuberculosis",
          "expected_year": 1994, "max_retries": 0,
          "cache_dir": cache_dir}),
    ]
    for name, tool, params in calls:
        t = time.perf_counter()
        try:
            r = lab.invoke(tool, params, network_allowed=True)["result"]
            works = r.get("works") or []
            out["results"].append({
                "adapter": name, "status": "success",
                "count": r.get("count"),
                "total_reported": r.get("total_reported"),
                "first_title": works[0].get("title") if works else
                               r.get("title"),
                "auth_mode": r.get("auth_mode"),
                "cache_hit": (r.get("provenance") or {}).get("cache_hit"),
                "resolved": r.get("resolved"),
                "bibliographic_check": r.get("bibliographic_check"),
                "retraction_status": r.get("retraction_status"),
                "latency_s": round(time.perf_counter() - t, 3)})
        except Exception as e:
            d = e.to_dict()["error"] if hasattr(e, "to_dict") else \
                {"code": "error", "message": str(e)}
            out["results"].append({
                "adapter": name, "status": "error",
                "error_code": d["code"], "error_message": d["message"],
                "details": d.get("details"),
                "latency_s": round(time.perf_counter() - t, 3)})
        print(out["results"][-1], flush=True)
        time.sleep(3.2)

    # cache replay: repeat the first successful search; must be a hit
    for (name, tool, params), res in zip(calls, out["results"]):
        if res["status"] == "success" and "search" in tool:
            t = time.perf_counter()
            r = lab.invoke(tool, params, network_allowed=True)["result"]
            out["cache_replay"] = {
                "adapter": name,
                "cache_hit": (r.get("provenance") or {}).get(
                    "cache_hit", r.get("cache_hit")),
                "count": r.get("count"),
                "latency_s": round(time.perf_counter() - t, 4)}
            print(out["cache_replay"])
            break
    with open(os.path.join(HERE, "LITERATURE_LIVE_RESULTS.json"),
              "w") as fh:
        json.dump(out, fh, indent=2, default=str)
    return 0


if __name__ == "__main__":
    sys.exit(main())
