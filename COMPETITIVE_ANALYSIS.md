# Competitive Analysis

Sia's differentiation is the operating model, not a feature checklist:
**agent-operated laboratory** vs autonomous scientist vs conventional RAG
vs notebook vs workflow engine.

| System class | Examples (verified refs in SCIENTIFIC_RESEARCH_REGISTRY.json) | Strength | Limit Sia addresses |
|---|---|---|---|
| Autonomous prior autonomous research system | prior work Scientist prior systems; a prior autonomous research system "a prior autonomous research system" (prior published work, Apache-2.0, audited Phase II at commit ``) | End-to-end task->experiments->ablations->sealed final eval->post-hoc->paper driven by launched coding agents | Validity/review limits; full-permission agent launching, paid keys, mandatory pipeline remove scientist judgment. Sia keeps the host agent as scientist; task contracts, evaluation evidence, ledgers and claims grounding are native Sia instruments |
| Evaluator-guided discovery | FunSearch, AlphaEvolve, AlphaTensor, AlphaGeometry | Verifiable discoveries in closed domains | Needs cheap exact evaluators; proprietary stacks. Sia provides host-controlled search + evaluator instruments, local-first, zero mandatory cost |
| Symbolic regression | PySR, AI Feynman | Interpretable equation discovery | Single-purpose. Sia embeds GP symbolic regression in a full lab; PySR remains an adapter candidate |
| Research assistants / RAG | Conventional retrieval chatbots | Fast literature Q&A | Weak provenance, no computation/experiments. Sia: claim-evidence graph, computation, reproducibility |
| Notebooks | Jupyter, Marimo | Interactive exploration | Hidden state, weak provenance. Sia records manifests regardless of frontend; Marimo/Jupyter are interop |
| Workflow engines | Snakemake, Nextflow, DVC, MLflow | Reproducible pipelines/tracking | Pipeline-first, agent-hostile. Sia graphs are agent-built/revisable; export/interop candidates |
| Formal provers | Lean, Z3, cvc5 | Machine-checked proof | Steep authoring. Sia: propositional core + adapter path, honest status |
| Scholarly APIs | OpenAlex, Crossref, Semantic Scholar, arXiv | Open metadata at scale | Rights/rate limits differ per source. Sia adapters encode terms; core works offline |

No benchmark superiority is claimed here. Comparative claims require the
controlled A/B/C benchmark protocol in QUALITY_AND_BENCHMARKS.md with actual
measured results; until then this analysis is qualitative and sourced.
