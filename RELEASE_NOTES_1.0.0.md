# Sia Research Lab 1.0.0 — Release Notes

**Author:** Yusuf Hany (Yuhan Labs)
**Date:** 2026-12-28 · **Licence:** Apache-2.0 ·
**Repository:** https://github.com/YuhanLabsAI/Sia

Sia is a comprehensive scientific laboratory that any compatible AI
agent can install, understand, control, operate, and extend. The host
agent remains the researcher and decision-maker; Sia provides the
instruments. Sia is not an autonomous agent, chatbot, multi-agent
framework, model wrapper, conventional RAG application, or predefined
research pipeline. No internal language model is required, and core
functionality requires zero paid services: the core is Python standard
library only (Python >= 3.10), with NumPy/SciPy/SymPy as optional
accelerators when already available.

## Inventory (frozen, runtime-verified)

50 logical research engines, **210 executable tools**, **29 SRP
operations** (SRP wire protocol_version 1.0), 37 skills, 29 prompts,
16 domain packs, persistent research workspaces, evidence and
provenance infrastructure, and universal interfaces (Python SDK, CLI,
MCP server, REST/OpenAPI, JSON Schema contracts). Counts match
`sia capabilities`, `CAPABILITY_VALIDATION_MATRIX.csv` (210 rows) and
`schemas/tool-registry.json`.

## What is new in 1.0.0

- **SRP 1.0 final:** 29 operations (six additive over the
  23-operation draft: protocol self-description, workspace
  checkpoint/restore/branch/checkpoints, execution checkpoint),
  per-operation parameter schemas, strict unknown-parameter and
  non-finite rejection, generated schemas with drift tests, and a
  runnable conformance suite (`sia conformance`). Interface
  equivalence across SDK/CLI/MCP/REST is test-proven.
- **Literature (+5 tools):** PubMed, Europe PMC, Unpaywall,
  federated search with per-source honest errors, and live
  multi-source retraction checking. Existing adapters hardened:
  cache body-hash integrity, identity parameters stripped from cache
  keys, 429/5xx retry honouring Retry-After, richer records.
- **Provenance (+3 tools):** claim-evidence-source graph audit,
  W3C PROV-JSON / RO-Crate 1.1 export, and structural verification.
- **Numerical audit:** 14 defect classes found by running the code
  (QR-based OLS, common-sample AR AIC, signed one-sided power,
  propensity balance, Rosenbaum overflow, change-point cancellation,
  DiD cluster degrees of freedom, and others), each fixed with a
  regression test (`AUDIT_1_0_M1_M3.md`).
- **Security:** symbolic-expression AST whitelist (no in-process
  code execution via parsing), bubblewrap sandbox confinement where
  the OS allows it with honest downgrade reporting, SSRF host
  allowlist with redirect re-validation (extended to the new
  literature hosts), archive/workspace tamper hardening
  (`SECURITY_THREAT_MODEL.md`).
- **Performance/packaging:** lazy optional backends (cold import
  ~0.19 s vs ~0.86 s), wheel ships skills/prompts/schemas/domain
  packs, clean-install smoke verified. Not published to PyPI;
  install from the repository.
- **Evaluation:** benchmark suite v2 (24 harder tasks, hidden
  references withheld from the public tree), a preregistered A-E
  pilot, provenance/sealed/case-study/ablation reruns
  (`evaluation/final_1_0/FINAL_EVALUATION_REPORT.md`).
- **Paper:** an independent final paper (`paper/paper.md`); the
  0.3.0 paper is preserved unchanged under `paper/archive/0.3.0/`.

## Validation status (honest)

Classification over all 210 tools: 3 independently validated,
16 numerically verified, 180 implemented, 9 adapter-only,
1 partially implemented, 1 experimental. Most tools are implemented
and unit-tested rather than independently validated, and are labelled
as such. Live literature checks on 2026-12-28: PubMed, Europe PMC,
Crossref and arXiv answered; OpenAlex and Semantic Scholar returned
HTTP 429 on shared keyless budgets (live success with an operator key
remains unproven); Unpaywall live behaviour is unproven because it
requires a caller contact email and none is configured or invented.
The behavioural pilot reached ceiling in every condition (25/25 after
a recorded first attempt at 22/25): **no behavioural improvement,
harm, or equivalence is claimed.** No GPU backend is validated (the
build host has no GPU) and no accelerator compatibility is claimed.

## Install and upgrade

```bash
git clone https://github.com/YuhanLabsAI/Sia.git
cd Sia
python3 -m pip install -e .          # core: stdlib only
python3 -m pip install -e ".[all]"   # optional numpy/scipy/sympy
sia capabilities                     # 50 engines, 210 tools, 29 SRP ops
sia conformance
```

Upgrade from 0.1.0-0.3.0: `git pull && python3 -m pip install -e .
--upgrade`. Workspaces and execution graphs remain compatible.

## Breaking / behaviour changes

- Unknown SRP parameters are rejected; REST refuses non-loopback
  binds without `$SIA_REST_TOKEN`; sandboxed code is
  filesystem-confined by default where bubblewrap is available
  (grant paths explicitly with read_paths/write_paths).
- Carried from 0.3.0: `sia.simulation.sir` beta/gamma are textbook
  rates per unit time (R0 = beta/gamma); do not pre-scale beta by
  1/N. Old pre-scaled inputs and results are not comparable.

## Known limitations

See `KNOWN_LIMITATIONS.md`, which ships with the release. In short:
most tools are not independently validated; behavioural benefit is
unproven; no GPU/container/HPC/multi-node/non-POSIX validation;
sandbox confinement depends on OS support and is not a VM boundary;
no seasonal forecaster; review tools are checklists, not peer review.

## Licence and citation

Apache-2.0, Copyright Yusuf Hany / Yuhan Labs (see `LICENSE`,
`NOTICE`). Citation metadata: `CITATION.cff`.

## Adapter key status update

Semantic Scholar key status (2026-12-28): an operator API key was approved (approved limit 1 request/second). The adapter sends it only as the `x-api-key` header from `$SIA_SEMANTIC_SCHOLAR_API_KEY` (never in URLs, provenance, cache keys, or logs) with 429/5xx retry and Retry-After/backoff. A live test with the key still returned HTTP 429 on search/paper endpoints and HTTP 404 on a DOI lookup, so **live Semantic Scholar success is not claimed**. OpenAlex key approval is still pending an operator action; its live success is likewise unproven (HTTP 429 keyless).
