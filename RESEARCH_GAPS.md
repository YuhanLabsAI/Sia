# Research Gaps

Honest gaps between the directive's ambition and verified delivery.
Statuses: `REQUIREMENTS_TRACEABILITY.json`, `IMPLEMENTATION_BACKLOG.json`.

1. **Verification scope.** 0.2.0 is unit/integration tested (full
   unittest suite; exact count in `the release documentation`) and
   benchmarked on narrow measured tasks. That is not validation on
   arbitrary real-world data, and file existence is not validation.
2. **GPU unvalidated.** No GPU on the build host; CUDA/ROCm/Metal claims
   are explicitly not made. CuPy/JAX/PyTorch paths need hardware tests.
3. **Live source adapters.** Crossref, arXiv and Semantic Scholar
   answered in live validation (2026-12-28, `LIVE_NETWORK_VALIDATION.json`);
   OpenAlex returned persistent HTTP 429, so a successful live OpenAlex
   call remains unproven (polite-pool `mailto` + Retry-After/backoff are
   implemented and mock-tested).
4. **Formal proving depth.** Core is propositional; SMT-LIB/Lean tools
   are adapters over optional external solvers and return structured
   `unavailable` when absent. No theorem-proving claim beyond that.
5. **Sensitivity.** One-at-a-time plus Sobol global sensitivity
   (`sia.sensitivity.sobol`, Phase II); estimator variance at small
   sample sizes must be reported, not hidden.
6. **Semantic retrieval.** Lexical TF-IDF/BM25 core; embedding/ANN
   (FAISS/Qdrant/LanceDB) optional adapters, no mandatory model.
7. **Causal inference.** DAG/propensity/AIPW/IV/DiD/sensitivity-bounds
   instruments with stated assumptions (Phase II); they do not create
   identification. Deeper refutation suites (DoWhy/EconML) remain
   adapter territory.
8. **PDE simulation.** Explicit schemes only; FEniCSx/FiPy/OpenModelica
   are external/copyleft-constrained paths.
9. **Distributed computing.** Single-host resource-aware execution;
   Dask/Ray/MPI scale-out is designed, not validated.
10. **Benchmarks A/B/C.** Protocol defined (QUALITY_AND_BENCHMARKS.md);
    only a scripted-solver proxy has run. True host-agent LLM evaluation
    is blocked (no paid model authorized), so no comparative improvement
    claim is made.
11. **Release distribution.** Licence resolved: Apache-2.0, public at
    https://github.com/YuhanLabsAI/Sia, the project specification
    included (2026-12-28). Remaining: PyPI/distribution naming
    (`sia-research`) availability must be rechecked before any PyPI
    release; no PyPI publication is claimed.
12. **Domain packs.** Manifest model defined; depth per discipline
    (libraries, equations, datasets, validation) grows pack by pack with
    ethics/safety controls; no unvalidated professional capability claimed.
