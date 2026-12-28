# Quality and Benchmarks

## Quality standards (measurable where possible)
Citation accuracy, evidence quality, mathematical correctness, numerical
accuracy, statistical validity, methodological validity, reproducibility,
novelty assessment discipline, uncertainty representation, contradiction
detection, execution integrity, research completeness, resource efficiency,
interoperability, security, failure recovery, documentation accuracy.
Automated verification is distinguished from expert scientific judgment;
unsupported confidence scores never substitute for evidence. Known
limitations: `KNOWN_LIMITATIONS.md`.

## Test programme
Unit, integration, end-to-end, scientific-correctness, numerical-accuracy,
property-based, regression, performance, security, compatibility,
reproducibility, agent-interoperability, and failure-recovery tests.
Numerical tests compare against analytical/reference values with justified
tolerances, invariants, and boundary conditions.

## Benchmark tasks (directive section 26; 20 defined tasks, plus 10 Phase II measured tasks in `benchmarks/tasks.json` — 30 defined in total)
1. Multi-source literature review. 2. Invalid citation detection.
3. Mathematical problem solving and verification. 4. Reproduction of
published results. 5. Algorithm performance comparison. 6. Real dataset
analysis. 7. Evidence-backed knowledge graph construction. 8. Numerical
simulation accuracy. 9. Statistical hypothesis testing. 10. Contradictory
evidence detection. 11. Algorithm improvement exploration. 12. Interrupted
research recovery. 13. Integration with different host agents. 14. Local
operation without an internal model. 15. Operation without paid services.
16. Prompt-injection resistance. 17. Scientific code isolation. 18.
Portable research project reproduction. 19. Artifact integrity.
20. Resource optimization.

## Comparative protocol
Baseline A: host agent, native tools only. Baseline B: native tools + Sia
skills/prompts. Experimental C: complete Sia toolkit. Control model, task,
resources, execution budgets, evaluation criteria. Measure scientific and
citation accuracy, evidence coverage, reproducibility, numerical error,
task completion, execution time, memory, computational efficiency, failure
rates, and research limitations. Repeated trials where appropriate. Report
actual measured results including negative findings in
`BENCHMARK_RESULTS.json` (owned by the integrating agent's benchmark run).
**No benchmark improvement is claimed in this documentation.**

## Release acceptance checklist (directive section 31)
Independent installation; functional engines; discoverable/executable
tools; working SRP; agent-controlled orchestration; universal interfaces;
skills/prompts; agent instructions; model/provider independence;
local-first; zero mandatory paid dependency; evidence traceability;
reproducible experiments; mathematical/computational validation;
innovation instruments; extensible domain packs; secure execution;
resource-aware computing; persistent workspaces; real benchmark results;
complete documentation; licence compliance; requirements traceability;
explicit limitations. Each item is checked against evidence, not file
existence. Licence (Apache-2.0) and public repository publication were
resolved 2026-12-28; PyPI publication remains a separate, explicit
decision and has not happened.

## Phase II measured results (Track F)

Measured by `benchmarks/run_benchmarks.py --repeats 5`
(median times, fixed seeds, environment recorded in
`BENCHMARK_RESULTS.json`; failures recorded as failures). Phase II:
**10/10 tasks
passed** pre-stated tolerances; legacy A/C baselines
7/7 and
7/7 ok.

| task | value | reference | abs error | verdict |
|---|---|---|---|---|
| phase2-meta-analysis-reference | 0.304082 | 0.304082 | 0 | PASS |
| phase2-power-analysis-reference | 0.80146 | 0.8015 | 4.04421e-05 | PASS |
| phase2-causal-did-known-effect | 2.55063 | 2.5 | 0.0506319 | PASS |
| phase2-causal-iv-known-effect | 2.95172 | 3 | 0.0482831 | PASS |
| phase2-causal-aipw-known-effect | 2.05313 | 2 | 0.0531306 | PASS |
| phase2-sobol-ishigami | 0.0451033 | 0 | 0.0451033 | PASS |
| phase2-timeseries-forecast-vs-naive | 0.242039 | 1 | 0.757961 | PASS |
| phase2-sealed-tamper-detection | 2 | 2 | 0 | PASS |
| phase2-ablation-factorial-interaction | 4 | 4 | 0 | PASS |
| phase2-publishing-export-correctness | 7 | 7 | 0 | PASS |

Six end-to-end demonstrations (`demonstrations/`, each script + generated
report + artifacts) cover algorithm discovery, optimization convergence,
statistical uncertainty, synthetic evidence synthesis, controlled
comparison with sealed final evaluation over the full SRP lifecycle, and
manuscript generation from verified artifacts. Detail:
`SCIENTIFIC_VALIDATION_REPORT.md`.

Host-agent behavioral evaluation: scripted-solver **proxy** only
(A naive mean total 0.446,
B method-notes 0.896,
C toolkit 0.975 on 8 matched
tasks). True LLM Baselines A/B/C and Baseline D (external autonomous-system comparison) are
**BLOCKED** (no paid model authorized; D additionally needs Docker +
coding-agent CLIs + paid keys). Proxy numbers are not LLM behavioral
evidence. See `HOST_AGENT_EVALUATION_REPORT.md` and `evaluation/README.md`.
**No benchmark improvement over any external system is claimed.**
