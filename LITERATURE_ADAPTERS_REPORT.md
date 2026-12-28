# Literature Adapters Report — Sia Research Lab (Phase III track)

Date: 2026-12-28. Runner:
`evaluation/phase3_track/run_literature_live.py`; raw data:
`evaluation/phase3_track/LITERATURE_LIVE_RESULTS.json`.
No live-success claim below lacks a documented real response.

## Why OpenAlex kept returning 429 (root cause found)

OpenAlex changed its access model in February 2026: the `mailto`
polite pool was replaced by API keys (OpenAlex help centre,
"Deprecations": https://help.openalex.org/api/deprecations/). Keyless
use shares a small daily budget per network; a free key gets its own
daily budget. This environment egresses through a shared IP whose
keyless budget is exhausted by other users.

Measured live, 2026-12-28 (one attempt, no retry hammering):
HTTP 429, `Retry-After: 59460` (~16.5 h, i.e. until UTC midnight),
`X-RateLimit-Limit: 1000`, `X-RateLimit-Remaining: 0`. An earlier
same-day probe saw `Retry-After: 60048`. The adapter surfaces this as
a structured `rate_limited` error with the headers attached instead
of blocking or fabricating results.

Fix implemented: optional caller API key via `$SIA_OPENALEX_API_KEY`
(preferred) sent as `Authorization: Bearer` header — never in the URL,
provenance, or cache key. `mailto` is still accepted for compatibility
but documented as no longer raising limits. **OpenAlex live success
remains unproven in this environment** because no key is configured
here; the key path is unit-tested with a mocked opener
(`tests/test_phase3_track.py`). Unblocking requires the operator to
register a free OpenAlex key and set the env var — Sia ships no
identity and invents none.

## Live status per adapter (2026-12-28, query "attention is all you need", limit 2)

| Adapter | Live result | Latency |
|---|---|---|
| OpenAlex | **429 rate_limited** (keyless budget exhausted, above) | 0.78 s |
| Crossref | Success, 2 works, 1,420,117 total reported | 7.47 s |
| arXiv | Success, 2 works, 739,113 total reported | 0.37 s |
| Semantic Scholar | **429 rate_limited** (keyless shared pool; succeeded in Phase II, fails now — pool contention is real and variable) | 1.00 s |
| DOI verify (Colditz 1994, `10.1001/jama.1994.03510330076038`) | Resolved via Crossref, bibliographic verdict `match` (title Jaccard 1.0, year 1994), retraction status `no_signal_found` | 0.59 s |
| Cache replay (Crossref repeat) | `cache_hit: true`, same count | 0.0007 s |

Semantic Scholar fix mirrors OpenAlex: optional free key via
`$SIA_SEMANTIC_SCHOLAR_API_KEY` (`x-api-key` header). Live success
with a key is likewise unproven here (no key configured).

## Implemented in this track

- **Retry/backoff**: 429/5xx only, `Retry-After` honoured in both
  delta-seconds and HTTP-date forms, exponential backoff otherwise,
  waits >10 s surfaced as structured errors, `max_retries` bounded
  [0, 5], rate-limit headers captured into error details/provenance.
- **Cache**: opt-in disk cache (`cache_dir` param or
  `$SIA_LITERATURE_CACHE`), TTL, atomic writes, errors never cached,
  identity params stripped from keys, hits labelled with age and
  original retrieval time. Measured hit: 0.05–0.7 ms vs 0.4–7.5 s live.
- **Response-size cap** 10 MiB on all adapters (untrusted payloads).
- **Provenance** on every search: source, query, retrieval time,
  HTTP status, cache status, attempts, rate headers, total reported,
  and a search-reproducibility note (upstream indexes change; a cache
  hit replays verbatim).
- **Richer records**: OpenAlex `is_retracted`, `referenced_works`
  (capped 200 + count + truncation flag) for citation-graph building;
  Crossref `update-to`, container, cited-by count, score; arXiv
  summary, categories, DOI, journal-ref, updated date, total results,
  HTTPS endpoint, and in-process enforcement of arXiv's 1-request/3 s
  terms; Semantic Scholar reference count, publication date, fields
  of study, TLDR.
- **Dedup**: canonical DOI (prefix/case/punctuation variants), arXiv
  id, exact normalized title, fuzzy title (token Jaccard, default
  threshold 0.92) with rare-token blocking; kept records accumulate
  `merged_from` provenance; inputs not mutated. 10k records: 0.47 s.
- **DOI resolution + bibliographic verification**: Crossref 404 →
  `resolved: false` (not an exception); expected title/year checking
  with a labelled token-overlap heuristic; retraction/correction/
  expression-of-concern classification from `update-to`.
- **Retraction awareness**: OpenAlex `is_retracted` and Crossref
  `update-to` flow into records; `sia.retrieval.retraction_check`
  classifies supplied records offline. Absence of a signal is never
  presented as proof of no retraction.
- **Citation graphs / evidence retrieval**: existing traversal +
  graph-explore tools now have real inputs from OpenAlex
  `referenced_works`; extractive synthesis and claim-evidence tools
  unchanged.
- **Local semantic retrieval (stdlib-only)**: LSA (truncated SVD of
  TF-IDF via deterministic power iteration) behind
  `sia.retrieval.hybrid_rank` with `local_semantic="lsa"`. It captures
  corpus-local co-occurrence (query "feline" ranks a kitten/cat
  document with no "feline" token first in the unit test) and is
  labelled as not-a-pretrained-embedding everywhere. Cost measured:
  5.17 s for 1000 docs/16 dims vs 21 ms TF-IDF — opt-in only, bounded
  5000 docs/2000 terms/64 dims. Caller-supplied embeddings remain
  supported.

## Blocked / not claimed

- OpenAlex and Semantic Scholar live success **with keys**: blocked on
  operator-provided free keys; keyless success is currently
  rate-limited in this environment and may work elsewhere/elsewhen.
- No full-text retrieval; metadata/abstracts only, per source terms.
- Search reproducibility is bounded by upstream index drift; the cache
  is the reproducibility mechanism, and hits say so.

## 1.0.0 update (2026-12-28)

Five tools added (210 total): PubMed, Europe PMC, Unpaywall,
federated search, live multi-source retraction checking; existing
adapters hardened (cache body-hash integrity, identity parameters
stripped from cache keys, unified 429/5xx Retry-After handling,
richer records, PMID/PMCID dedup). Live evidence and limits:
`LITERATURE_PROVENANCE_1_0_REPORT.md` and
`evaluation/literature_1_0/LIVE_RESULTS.json`. OpenAlex and Semantic
Scholar returned HTTP 429 keyless; Unpaywall live behaviour is
unproven (caller contact email required, none invented).
