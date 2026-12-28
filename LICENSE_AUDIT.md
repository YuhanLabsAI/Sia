# License Audit

**Sia's own licence: Apache-2.0 (decided and published 2026-12-28).**
`LICENSE` contains the full Apache License 2.0 text and `NOTICE` states
"Copyright 2026 Yusuf Hany / Yuhan Labs" (both verified directly,
Phase II Track A). Repository https://github.com/YuhanLabsAI/Sia is
public under the YuhanLabsAI organisation.
(Historical note: earlier on 2026-12-28 the licence was pending and a
private `yusufhanyy/sia` repository was used; that state is superseded.)

## Core
Python standard library only (PSF License). No third-party code bundled.
Zero mandatory paid services; hardware/electricity/network and optional
user-configured services are separate costs, stated as such.

## Optional dependencies (user-installed)
NumPy BSD-3-Clause (vendored components and wheel-bundled OpenBLAS/
libgfortran carry separate terms), SciPy BSD-3-Clause, SymPy BSD-3-Clause.
Retain notices; re-audit exact versions at packaging time.

## Evaluated technologies
Per-technology licence, verification status, and redistribution
obligations: `TECHNOLOGY_REGISTRY.json`. Copyleft technologies (SageMath
GPL, DEAP LGPL-3.0, PyMuPDF AGPL-3.0/commercial, OpenModelica
AGPL/OSMC-PL, FEniCSx LGPL-3.0, Nix LGPL-2.1) are rejected as bundled
dependencies (Apache-2.0 core; copyleft bundling would change the
distribution terms and needs a separate legal review). Unverified entries
(Pyserini, Tantivy, FiPy, MPI implementations, OCI/JSON Schema/OpenAPI/MCP
specification licences) must be verified before any bundling or
redistribution claim.

## Data and content rights
Scholarly metadata/full-text rights differ per source and per item
(OpenAlex CC0 metadata; Crossref abstracts publisher-owned; Semantic
Scholar attribution + non-commercial data terms; arXiv per-paper licence;
Europe PMC/PubMed/Zenodo/OpenAIRE per-item). Adapters must encode
attribution, rate limits, and redistribution limits; Sia never republishes
restricted content. Model weights, datasets, and domain-pack materials
carry their own licences and must be audited per pack.

## Upstream evaluated in Phase II
Sia's discovery instruments at commit
`` is Apache-2.0 (verified from
its LICENSE/pyproject.toml/CITATION.cff; no upstream NOTICE). No upstream
code or text is bundled in Sia; instrument concepts are independently
reimplemented. Any future reuse must retain Apache-2.0 notices and be
recorded here and in `NOTICE` in the same change (see
`the design documentation` UID-012). Third-party components
pinned upstream were not licence-audited and must not be bundled.

This audit is engineering documentation, not legal advice. Commercial
distribution questions need Yusuf's decision and, where appropriate,
legal review.
