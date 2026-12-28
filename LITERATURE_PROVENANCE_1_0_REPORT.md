# Literature + Provenance — Sia 1.0 track report

Date: 2026-12-28. Base: Phase III (0.3.0, 50 engines / 202 tools).
This track: **50 engines / 210 tools** (+8), SRP unchanged (23 ops).
Live runner: `evaluation/literature_1_0/run_live.py`; raw results:
`evaluation/literature_1_0/LIVE_RESULTS.json`. Free endpoints only;
no paid service, no invented contact identity.

## New adapters (`src/sia/literature.py`)

- `sia.discovery.search_pubmed` — NCBI E-utilities esearch+efetch:
  title, structured abstract, authors, journal, year, DOI, PMID,
  PMCID, publication types, MeSH (capped), comments/corrections,
  derived `is_retracted`. Keyless 3 req/s enforced in-process;
  free key via `$SIA_NCBI_API_KEY`; contact email only if supplied.
- `sia.discovery.search_europepmc` — Europe PMC core search, cursor
  pagination (`next_cursor_mark`), PMID/PMCID/DOI, abstract, cited-by,
  OA flag + full-text URLs, publication types.
- `sia.discovery.unpaywall_lookup` — OA status/locations for a DOI
  (best location, licence, version, host type); 404 → `found: false`.
  Unpaywall requires a contact email: caller-supplied
  (`params.email` / `$SIA_CONTACT_EMAIL`) or the tool refuses before
  any request. The email is stripped from cache keys/records.
- `sia.discovery.search_all` — federated search over any subset of
  {openalex, crossref, arxiv, pubmed, europepmc, semantic_scholar}
  with per-source honest status (a 429 is reported with its code and
  details; other sources still return; nothing is fabricated), then
  deduplication with `merged_from` provenance. Defaults avoid the two
  keyless-shared-budget APIs.
- `sia.retrieval.retraction_check_doi` — live multi-source check:
  Crossref `update-to` + Europe PMC publication types (OpenAlex
  opt-in via `include_openalex`). Strongest signal wins; errored
  sources are listed, not dropped; `no_signal_found` is explicitly
  not proof of no retraction.

## Hardening of existing adapters

- Shared fetch machinery unified: Semantic Scholar now delegates to
  `research._get_json_meta`; arXiv/PubMed text fetch gained the same
  429/5xx retry with Retry-After (delta + HTTP-date), >10 s waits
  surfaced as structured `rate_limited`, size cap, rate headers.
- Cache: body SHA-256 recorded and verified on read (tampered/corrupt
  entry = miss, never replayed); identity params (`mailto`,
  `api_key`, `email`) stripped from keys; unique temp files for
  concurrent writers; errors never cached (unchanged).
- Dedup: PMID/PMCID identity keys in addition to DOI/arXiv/title;
  identities of merged duplicates registered for later copies;
  missing fields (abstract, year, authors, ids, OA) filled from
  duplicates without overwriting; a retraction signal from any copy
  is preserved; title normalization folds Unicode accents.
- Richer records: OpenAlex abstract (reconstructed from inverted
  index), venue, OA status, PMID/PMCID; Crossref abstract (JATS
  stripped), licences, ISSN; arXiv `arxiv_id`, PDF URL; Semantic
  Scholar PMID/PMCID.
- Offline `sia.retrieval.retraction_check` now also reads
  `retraction_status`, PubMed/Europe PMC publication types and
  PubMed comments/corrections.

## Provenance (`src/sia/provenance.py`)

- `sia.evidence.claim_graph` — claim–evidence–source graph with
  audit findings: unsupported / only-contradicted claims,
  contradictory evidence, orphan evidence, unknown sources,
  evidence without source or locator, retracted (error) and
  corrected/concern (warning) sources cited as support,
  classification stronger than evidence
  (`verified_fact`/`experimentally_supported` with no support),
  claim-support cycles (iterative DFS), duplicate-id rejection,
  canonical `graph_sha256`.
- `sia.provenance.export` — W3C PROV-JSON (entities for
  claims/evidence/sources/artifacts, activities, agents,
  wasDerivedFrom with stance, wasGeneratedBy, used,
  wasAssociatedWith) or RO-Crate 1.1 (descriptor, root Dataset with
  hasPart, File entities with sha256/contentSize, ScholarlyArticle
  sources with DOI identifier, Claim entities, evidence CreativeWork
  linked via about/isBasedOn). Creators/agents only when supplied.
- `sia.provenance.verify` — structural verification of either
  format: prefixes/context, descriptor + conformsTo, root Dataset,
  duplicate ids, dangling references (relations, hasPart, about,
  isBasedOn, creator), timestamp shape, and SHA-256/contentSize
  agreement when artifact contents are supplied. Integrity only —
  not authorship or truth.
- Workspace `prov_json()` / `ro_crate()` now delegate to these
  exporters, so workspace exports include the knowledge-store
  claim–evidence graph, artifact generation activities and ISO
  timestamps (previously artifacts/activities only, float times).

## Live evidence (2026-12-28T15:19:40Z, one attempt per source)

| Check | Result | Latency |
|---|---|---|
| PubMed "BCG vaccine tuberculosis" limit 2 | OK, 11,699 total reported | 1.69 s |
| Europe PMC same query | OK, 38,904 total reported | 3.29 s |
| Crossref "attention is all you need" | OK, 1,420,138 total | 6.48 s |
| Crossref cache replay | `cache_hit: true`, identical | ~0.000 s |
| arXiv same query | OK, 739,113 total | 3.99 s |
| OpenAlex keyless | **429 rate_limited**, Retry-After 37,407 s (shared keyless budget exhausted; honest structured error) | 0.39 s |
| Semantic Scholar keyless | **429 rate_limited** (shared pool) | 0.80 s |
| Unpaywall | **Not run**: requires caller contact email, none configured, none invented. Unit-tested with mocks only — live success unproven. | — |
| Retraction check DOI 10.1016/S0140-6736(97)11096-0 | Aggregate `retracted`: Europe PMC reported the retraction; Crossref returned `no_signal_found` for the same DOI — exactly why the check is multi-source | 1.69 s |
| Federated `search_all` defaults (Crossref+Europe PMC+PubMed+arXiv) | All 4 sources OK, 8 works after dedup | 5.46 s |

OpenAlex/Semantic Scholar live success still requires operator free
keys (`$SIA_OPENALEX_API_KEY`, `$SIA_SEMANTIC_SCHOLAR_API_KEY`);
key paths are mock-tested. No retry hammering was done.

## Tests

- New `tests/test_literature_provenance.py`: 17 tests (mocked
  network): PubMed XML parse + retraction, Europe PMC parse/cursor,
  Unpaywall email requirement/404/cache identity stripping,
  federated partial-429 + dedup merge, retraction aggregation,
  arXiv 429-retry, cache-tamper miss, dedup PMID/Unicode/retraction
  preservation, offline retraction signals, claim-graph findings,
  PROV/RO-Crate export+verify+tamper/dangling detection, workspace
  export round-trip, network-disabled refusal.
- Full suite: **198 tests, OK (1 skipped)** — includes updated
  tool-count assertions (210) and regenerated
  `schemas/tool-registry.json` / `schemas/openapi.json`.

## Limits / not claimed

- Metadata/abstracts only; no full-text retrieval.
- Unpaywall live behaviour unproven (blocked on contact email).
- OpenAlex/Semantic Scholar keyless live success unproven in this
  environment (429 above); with-key success also unproven.
- Claim-graph/PROV/RO-Crate verification is structural; it does not
  judge evidence soundness, authorship, or truth.
- README/CHANGELOG version narrative left to 1.0 integration; counts
  updated where they describe the current catalogue.

## Key status update (2026-12-28)

Semantic Scholar key status (2026-12-28): an operator API key was approved (approved limit 1 request/second). The adapter sends it only as the `x-api-key` header from `$SIA_SEMANTIC_SCHOLAR_API_KEY` (never in URLs, provenance, cache keys, or logs) with 429/5xx retry and Retry-After/backoff. A live test with the key still returned HTTP 429 on search/paper endpoints and HTTP 404 on a DOI lookup, so **live Semantic Scholar success is not claimed**. OpenAlex key approval is still pending an operator action; its live success is likewise unproven (HTTP 429 keyless).
