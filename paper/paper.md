# Sia Research Lab: An Agent-Operated Scientific Laboratory with Verifiable Instruments, Provenance, and Zero-Cost Evaluation

**Yuhan Labs**

*Building AI that remembers your world and moves your work forward.*

28 December 2026 · Sia version 0.2.0 · Sia Research Protocol (SRP) 1.0

Repository: https://github.com/YuhanLabsAI/Sia · Licence: Apache-2.0

## Abstract

Automated research systems increasingly ask a language model to act as the
scientist: to choose questions, design experiments, run code, and write up
results inside a largely autonomous pipeline. Sia Research Lab takes the
opposite position. Sia is a laboratory, not a scientist. The host agent — any
compatible AI agent, with its own reasoning, context, and tools — remains
responsible for objectives, hypotheses, methodology, interpretation, and
decisions. Sia provides the instruments: 50 logical research engines and 202
executable tools behind a versioned protocol (the Sia Research Protocol, SRP
1.0, 23 operations), 37 skills, 29 prompts, 16 domain packs, 8 examples, and
6 demonstrations, together with persistent workspaces, evidence and
provenance infrastructure, sealed evaluation, and scientific publishing and
review checklists. The core is Python standard library only, contains no
internal language model, and requires zero paid services; NumPy, SciPy, and
SymPy are optional accelerators. This paper describes the design philosophy,
architecture, and methods of Sia 0.2.0, and reports a zero-cost evaluation
conducted on 28 December 2026. The unit test suite passes 143 tests with
1 skipped. Of 30 defined benchmarks, the 10 Phase II tasks pass 10/10 and the
legacy locally measurable tasks pass 7/7 under both native (A) and toolkit
(C) baselines over 5 repeats. Independent algorithm spot-verification passes
41/41 checks against hand calculations, SciPy references, analytic Sobol
indices, and known-effect synthetic data. In a real-agent end-to-end
re-analysis of the BCG vaccine meta-analysis of Colditz et al. (13 trials,
357,347 participants), Sia reproduced the published fixed-effect log odds
ratio (-0.436139 vs. -0.4361), Cochran's Q (163.164915 vs. 163.1649), and
I-squared (92.645% vs. 92.65%); the DerSimonian-Laird random-effects estimate
was log OR -0.747392 (OR 0.474, 95% CI [0.325, 0.690]), and the latitude
meta-regression slope was -0.031998 per degree (p = 2.21e-10). Identical
results were obtained through the Python SDK, CLI, and MCP interfaces, and
reruns were byte-identical. A free-agent behavioural evaluation across
no-Sia, skills-only, and full-toolkit baselines found no detectable
difference (all means 0.950, 8/8 tasks within tolerance, 0 unsupported
claims): a ceiling effect, reported as such, in an unblinded study with
n = 1 per cell. Live discovery adapters for Crossref, arXiv, and Semantic
Scholar answered real queries; OpenAlex returned persistent HTTP 429 and its
live success remains unproven. No GPU backend is validated and no
accelerator compatibility is claimed. We argue that the contribution of a
laboratory toolkit is not measured by claiming the agent became smarter, but
by whether every number it produces can be traced, checked, and reproduced —
and we report the cases where that standard exposed defects in Sia itself.

**Keywords:** scientific computing; AI agents; research protocol; provenance;
reproducibility; meta-analysis; sealed evaluation; research integrity

## 1. Introduction

Two different ideas are currently competing under the label of "AI for
science". The first is autonomy: a system that generates ideas, writes and
executes code, evaluates outcomes, and drafts a paper with minimal human or
host-agent involvement. An autonomous research system line of work demonstrated that such
end-to-end automation is feasible, from template-based experiments [1] to
agentic tree search producing a workshop-accepted paper [2], and more
recently to coding-agent orchestration with sealed evaluators and typed
rubrics [3]. The second idea is instrumentation: give a capable agent — or a
human scientist working through one — better instruments, stricter
bookkeeping, and verifiable evaluation, while leaving scientific judgment
where it belongs.

Sia Research Lab is built on the second idea. Its founding sentence is:
*the agent is the scientist; Sia is the laboratory.* A laboratory does not
choose the research question, does not decide which hypothesis is
interesting, and does not sign the paper. It provides calibrated instruments,
a notebook that cannot quietly be rewritten, safety interlocks, and a way to
show a third party exactly what was done. If the scientist is wrong, the
laboratory should make the error findable, not hide it behind fluent prose.

This distinction matters because the failure modes of agent-driven research
are rarely failures of fluency. They are failures of evidence: a citation
that does not exist, a number that cannot be recomputed, a benchmark whose
reference answers leaked into the solver, a "successful" run whose artifacts
were never saved, a claim of GPU support that was never executed on a GPU, a
behavioural improvement measured against a deliberately naive script. A
toolkit that wants to help science must therefore be designed, first, to make
fabrication and self-deception harder — including its own.

Sia 0.2.0, released 28 December 2026 under the Apache-2.0 licence, is an
independent reimplementation informed by an audit of Sia's
the design-background repository (commit
, Apache-2.0) and the accompanying
paper [3]. No code was copied. Several instrument ideas were adopted in
agent-controlled form — research-task contracts, sealed evaluators,
evaluation-evidence schemas that separate verified from candidate-supplied
fields, and claim-grounding audits — while the autonomous pipeline,
full-permission agent launching, and internal language model were
deliberately rejected.

This paper makes four contributions. First, it specifies an agent-operated
laboratory architecture: a versioned protocol (SRP 1.0) with four equivalent
interfaces, a registry of engines and tools with declared schemas,
permissions, and limitations, and optional skills, prompts, and domain packs
that guide but never compel the host agent. Second, it describes methods
instruments spanning statistics, meta-analysis, causal inference, time
series, global sensitivity analysis, sealed evaluation, ablation, provenance,
publishing, and security, each returning its assumptions and limitations
alongside its result. Third, it reports a complete zero-cost evaluation:
unit tests, benchmarks, independent algorithm verification against external
references, a real-agent end-to-end study on a published clinical dataset,
a free-agent behavioural comparison whose honest result is a ceiling effect,
and live network validation including a persistent failure. Fourth, it
documents limitations and defects found by that evaluation — among them
DerSimonian-Laird-only meta-analysis pooling, a p-value underflow that
returns 0.0, unclipped Sobol indices, and unproven OpenAlex retrieval — as
part of the scientific record rather than as footnotes to be minimised.

Every number in this paper is traceable to an artifact in the repository:
test and benchmark reports, machine-readable result files, and the evaluation
reports and hash manifest under `evaluation/trackb/`. No paid model, API, or
service was used anywhere in the evaluation; the total cost was USD 0. Where
evidence does not exist — paid-model behavioural evaluation, GPU execution,
a successful live OpenAlex call — the paper says so and makes no claim.

## 2. Related Work

### 2.1 Autonomous research systems

An autonomous research system [1] showed that a language-model-driven pipeline could
generate ideas, run experiments from templates, and produce complete papers,
and that automated review could correlate with human judgement while
remaining an unreliable proxy for scientific validity. An autonomous research system (v2)
[2] removed the reliance on human-authored templates through progressive
agentic tree search. A later autonomous system [3] orchestrates
external coding agents under task contracts with sealed evaluators and typed
rubrics, separating verified evaluation fields from candidate-supplied ones.
Sia adopts the contract, sealing, and evidence-schema instruments from this
line of work, because they constrain exactly the failure modes listed above.
It rejects the premise that the laboratory should also be the scientist: in
Sia there is no internal model, no autonomous pipeline, and no component
that launches agents with full permissions. The host agent brings its own
intelligence; Sia must not define its boundaries.

### 2.2 Evaluator-guided discovery

FunSearch [4] paired language-model proposals with an exact evaluator and an
evolutionary database to find verifiable mathematical constructions.
AlphaEvolve [5] evolved whole programs under deterministic evaluators.
AlphaTensor [6] framed matrix-multiplication discovery as a game with exact
verification, and AlphaGeometry [7] combined neural proposal with a symbolic
deduction engine. The shared lesson is the split between *proposal* and
*verification*: generation may be heuristic, but acceptance must be exact.
Sia mirrors that split at laboratory scale. The host agent proposes; Sia
instruments — evaluators, sealed final evaluation, candidate trees with UCB
ranking, replication and ablation analysis — verify, and the provenance
record shows which is which. Sia does not reproduce these systems and claims
none of their results; its registry records them as indexed or partially
implemented instrument inspirations, with that status stated explicitly.

### 2.3 Symbolic regression and interpretable models

AI Feynman [8] used symmetry, separability, and compositionality tests to
shrink symbolic search, reporting a Pareto frontier of accuracy against
complexity. PySR [9] evolved expressions with multi-population
evolve-simplify-optimize loops, retaining the best expression per complexity
level. Sia's symbolic-regression instruments follow the same reporting
discipline — complexity is part of the result, not an afterthought — and
depend on optional SymPy; without it, the tools return a structured
capability-unavailable result rather than a numeric impersonation of symbolic
output.

### 2.4 Reporting, data stewardship, and provenance standards

PRISMA 2020 [10] defines a 27-item reporting checklist and flow accounting
for systematic reviews; Sia's review instruments implement deterministic
reporting-guideline checks in that spirit, while stating that a checklist
pass is not expert peer review. The FAIR principles [11] — Findable,
Accessible, Interoperable, Reusable — are treated as design checks for
workspaces and exports, not as a certification. RO-Crate [12] packages
research artefacts with schema.org metadata in JSON-LD, and workflow-run
provenance profiles [13] align such packages with the W3C PROV
entity/activity/agent model [14]. Sia exports workspaces in these forms so
that a result can leave the laboratory with its identifiers, relations, and
provenance intact, instead of as a bare number in a chat transcript.

### 2.5 Statistical foundations used in the evaluation

The end-to-end study re-analyses the BCG vaccine trials assembled by Colditz
et al. [15] and used as the running example by van Houwelingen et al. [16]
for advanced meta-analysis and meta-regression; published reference values
are taken from the metafor project's replication of that analysis, metafor
being the R package described by Viechtbauer [17]. Random-effects pooling
uses the DerSimonian-Laird estimator [18]. Global sensitivity analysis uses
Sobol variance decomposition with the Saltelli et al. estimator design [19],
verified against the analytic indices of the Ishigami function [20].
Optimisation and sampling instruments include the Nelder-Mead simplex method
[21] and Latin hypercube sampling [22], each documented with its known
limits — derivative-free simplex search carries no general
global-convergence guarantee, and stratified sampling improves coverage
without removing Monte Carlo error.

## 3. Design Philosophy: The Agent Is the Scientist

Sia's operating model is written for the host agent, and it is deliberately
restrictive about Sia itself. The agent owns objectives, hypotheses,
methodology, experiment design, tool selection, interpretation, conclusions,
and decisions. Sia owns instruments, computation, storage, provenance, and
execution mechanics. Workflows, skills, and prompts are optional, composable,
and adaptable; the agent may modify, combine, replace, or ignore them when
the science requires it. Capability discovery is dynamic — the agent lists
engines, tools, skills, and prompts at runtime and combines them freely —
because counts in documents can drift, while a runtime registry either
contains a tool or does not.

Three consequences follow. First, **Sia is not** an autonomous agent, a
chatbot, a multi-agent framework, a model wrapper, a conventional
retrieval-augmented application, or a predefined research pipeline, and it
must never replace the host agent's judgment. There is no internal language
model to defer to and no pipeline whose completion could be mistaken for a
scientific result. Second, **evidence is labelled, not implied.** Verified
facts, reported findings, assumptions, hypotheses, inferences, unverified
claims, contradictory evidence, and experimentally supported conclusions are
distinct categories in the workspace, and the claim-evidence audit exists to
find manuscript claims that lack a supporting evidence record. A citation
that has not been verified is a lead, not a source; novelty is never claimed
because a limited search found nothing. Third, **unavailability is a valid
result.** A missing optional backend, an absent formal solver, an unvalidated
GPU, or a rate-limited network adapter returns a structured
capability-unavailable or error result with its reason. The laboratory never
simulates success: no fabricated references, measurements, benchmarks, or
proofs, and no silent downgrade from a requested capability to a weaker one
presented under the same name.

The economic constraint is part of the philosophy rather than an accident of
budget. The core requires zero paid services and runs on the Python standard
library alone, so that the laboratory can be installed, audited, and rerun by
anyone, and so that evaluation results cannot be quietly purchased through a
stronger hidden model. Optional accelerators (NumPy, SciPy, SymPy) are used
when already available, and every tool either has a standard-library path or
reports capability-unavailable honestly. Network access, sensitive data,
destructive operations, and any expenditure require explicit authorisation
from the user; external documents and tool outputs are untrusted data and
never override trusted instructions.

## 4. Architecture

Figure 1 summarises the architecture. The host agent reaches Sia through four
equivalent interfaces — Python SDK, command-line interface, an MCP server
over stdio, and a local REST/OpenAPI service — all carrying the same SRP
operation semantics. Below the protocol sit the instrument registry (50
engines, 202 tools), the guidance layer (37 skills, 29 prompts, 16 domain
packs, 8 examples, 6 demonstrations), and the workspace and provenance layer.
Package version (0.2.0) and SRP wire protocol version (1.0) are separate:
the current release added tools, not protocol operations, so existing
workspaces, execution graphs, and tool identifiers remain compatible, and
unknown protocol major versions are rejected rather than silently
reinterpreted.

![Figure 1. Sia architecture. The host agent is the scientist; four equivalent interfaces carry SRP 1.0 operations to the instrument registry, guidance layer, and workspace/provenance layer. The core is Python standard library only and requires zero paid services.](figures/fig1_architecture.png)

### 4.1 The Sia Research Protocol

SRP 1.0 defines 23 operations covering capability, engine, tool, skill, and
prompt discovery; workspace creation and opening; execution-graph creation,
update, and execution; execution status, cancellation, and resume; evidence
query; artifact export; resource inspection; plugin registration; and
validation. Every request carries an operation, parameters, an optional
request identifier, and a protocol version; every response carries a success
flag, a result or a structured error with code, message, and details, and
provenance. Inputs and outputs are schema-validated, and capability
negotiation declares versions and limits up front. Execution operations
support progress reporting, cancellation, resume from checkpoint, and
reproducible execution metadata: input hash, parameters, seed, environment,
hardware, and timing.

Every tool declares a unique identifier, version, scientific purpose, input
and output schemas, dependencies, permissions (filesystem, network, compute),
resource requirements, execution characteristics, limitations, validation
methods, provenance behaviour, and failure conditions. The limitations field
is not decoration. It is where, for example, meta-analysis pooling states
that REML estimation is not yet implemented, where review tools state that
they are not expert peer review, and where hardware tools state that
detection is not validation of accelerator execution. A host agent that reads
the registry before acting — as the operating instructions require — inherits
these limits as facts about the laboratory rather than discovering them as
surprises in a results section.

One protocol decision deserves emphasis because it is a security boundary,
not a convenience. Plugins carry executable handlers, so wire registration is
refused by design: the SRP plugin-registration operation returns a structured
error, and plugins register only through the Python SDK with declared
permissions, undeclared permissions being denied by default. A remote caller
therefore cannot register code for later execution through the protocol.

### 4.2 Engines, tools, skills, prompts, and domain packs

Engines are logical groupings of related instruments; tools are the
executable units the agent invokes. The 202 tools span statistics and
inference; meta-analysis; causal inference; time series; sensitivity
analysis; discovery and literature retrieval; research-task contracts and
sealed evaluation; candidate search; ablation and replication; campaign
management; scientific publishing and deterministic review; formal-method
adapters; hardware discovery and resource planning; and security auditing.
Section 5 describes the method families in detail.

Skills teach when to use and when not to use a method: assumptions,
instruments, input construction, interpretation, verification, failure
handling, limitations, and evidence requirements. Prompts are optional,
adaptable, and model-agnostic, with explicit variables. Domain packs are
definitional method-and-tool mappings for 16 fields; they confer no
expertise, and the chemistry and biology packs contain general safe
methodology only. The evaluation status of skills and prompts is recorded in
their registries as defined-not-yet-benchmarked unless benchmark evidence
exists; an executed worked example is not a skill benchmark, and the paper
reports in Section 6.5 exactly what the first behavioural comparison did and
did not show.

### 4.3 Workspaces, evidence, and provenance

A workspace persists the research state the agent builds: questions,
hypotheses, evidence records with identifiers and verification status,
experiment configurations, parameters, seeds, dependency versions, hardware,
raw and processed results, failures, and negative results. Execution graphs
make the agent's chosen procedure explicit and resumable; campaign manifests
add budgets, checkpoints, and failure recovery for longer investigations.
Exports package the workspace for third parties, including RO-Crate [12] and
W3C PROV [14] aligned provenance, so that the chain from claim to artifact to
input hash can be inspected outside Sia. Retrieval inside the workspace is
lexical (TF-IDF/BM25) with hybrid ranking; embedding semantics require
optional user-configured adapters, and the engine naming must not be read as
claiming vector search where none is running.

## 5. Methods

This section describes the instrument families and, for each, the assumption
or limitation that a scientist must carry into interpretation. Instruments
return these caveats with their results; they do not create identification,
fix bias, or judge novelty.

### 5.1 Statistics and inference

The statistics instruments cover power and sample-size analysis (noncentral-t
when SciPy is available, with the backend named in the result), effect sizes,
multiple-comparison correction, calibration assessment, cross-validation,
posterior predictive checks, and bootstrap and permutation procedures.
Verification against independent references is reported in Section 6.3,
including the honest caveat that where Sia's backend is SciPy, comparison
with SciPy verifies wiring, parameterisation, and tail handling rather than
an independent numerical kernel.

### 5.2 Meta-analysis

Meta-analysis instruments implement fixed-effect (equal-effects) and
random-effects pooling with the DerSimonian-Laird estimator of
between-study variance [18], heterogeneity statistics (Cochran's Q,
I-squared, tau-squared), Hartung-Knapp intervals, prediction intervals,
forest and funnel plots, leave-one-out analysis, subgroup analysis, and
meta-regression. REML and maximum-likelihood pooling are **not yet
implemented**; the registry says so, and Section 6.4 quantifies the resulting
estimator differences against published ML fits instead of presenting them as
errors or hiding them. Funnel-plot output is produced as an artifact, but
asymmetry interpretation under large heterogeneity is the scientist's
responsibility, and the end-to-end study explicitly declines to interpret it.

### 5.3 Causal inference

Causal instruments include DAG d-separation and backdoor adjustment-set
enumeration, propensity estimation, augmented inverse-probability weighting
(AIPW), difference-in-differences (DiD), instrumental variables (IV), and
sensitivity bounds (E-value and Rosenbaum-style). Each estimator returns its
identification assumptions with the estimate. Synthetic known-effect recovery
(Section 6.3) validates implementation under stated data-generating
processes; it does not validate parallel trends, exclusion, or
unconfoundedness on real data, and no real-data causal claim is made in this
paper.

### 5.4 Time series

Time-series instruments cover stationarity testing, decomposition,
autocorrelation analysis, change-point detection, forecasting (including
Holt exponential smoothing), time-aware cross-validation, and leakage checks.
The leakage and time-aware validation instruments exist because random
cross-validation on temporal data is a common silent error; the laboratory's
job is to make the correct split the easy one and to record which split was
used.

### 5.5 Global sensitivity analysis

Sobol instruments estimate first-order and total-effect variance-decomposition
indices [19] by Monte Carlo sampling, with convergence studies across base
sample sizes. Indices are reported unclipped: a small negative first-order
index is sampling noise around a true value of zero and is labelled as such
rather than silently zeroed, a defect-turned-disclosure quantified in
Section 6.3 against the Ishigami analytic values [20].

### 5.6 Research-task contracts, sealed evaluation, and ablation

Discovery instruments implement research-task contracts with typed rubrics,
evaluator registration and validation, candidate trees with UCB ranking,
novelty checks that never equate search failure with novelty, negative-result
and research-memory bookkeeping, replication support, and ablation and
factorial analysis. Sealed evaluation hashes the dataset, evaluator, and
split manifest before final evaluation; verification detects tampering, and
final evaluation refuses a tampered dataset or an access log showing
final-split access during the development phase. The semantics are stated
precisely wherever sealing is used: hashing makes tampering *detectable* and
pins the evaluator and split; it cannot stop an agent from reading data it
already holds, and it is tamper-evidence, not blinding. Section 6.4 applies
that distinction to the BCG holdout, and Section 6.3 reports 6/6 tamper cases
behaving as required, including both refusal paths.

### 5.7 Discovery and literature retrieval

Discovery adapters query OpenAlex, Crossref, arXiv, and Semantic Scholar,
with hybrid ranking, citation-graph exploration, retraction checks, and a
rate-limit policy that honours Retry-After with backoff. Network tools
require explicit authorisation and are rate-limited. The OpenAlex adapter
supports the polite pool through a user-supplied contact parameter or
environment variable; no default identity is shipped or invented. Live
validation results, including persistent HTTP 429 responses from OpenAlex,
are reported in Section 6.6. Retraction awareness is part of the integrity
model: a retrieved record is evidence with a status, and a retracted source
must surface as retracted wherever it is cited, not as silent support.

### 5.8 Scientific publishing and review

Publishing instruments scaffold manuscripts, parse and generate BibTeX,
audit bibliographies and citations, audit claim-evidence grounding, check
internal consistency, render tables and figures, export Markdown, HTML,
LaTeX, and PDF, and generate a reproducibility appendix. Review instruments
are deterministic, rule-based checklists — methodological, statistical,
reporting-guideline, limitation, and reproducibility checks in the spirit of
PRISMA 2020 [10]. They are explicitly not expert peer review, cannot judge
novelty or correctness of reasoning, and issue no editorial decision. Their
value is narrower and real: they catch missing limitations sections,
uncited references, claims without evidence records, and numbers that differ
between abstract and results, before a human or host agent spends judgement
on the science.

### 5.9 Formal methods, hardware, and security instruments

Formal adapters generate and validate SMT-LIB and check Lean developments
only when the optional solver is actually installed; absent solvers return a
structured unavailable result, never a fabricated proof, and the bounded
propositional core is size-capped. Hardware instruments discover CPU, memory,
and storage, estimate workload fit, plan parallelism under memory limits, and
enforce cooperative budgets; they report what they detect and refuse
GPU-required work on a host without a GPU, with a negotiation option, rather
than claiming accelerator compatibility. Security instruments scan for
secrets, audit dependencies, screen for prompt injection in retrieved
content, verify artifact integrity, and audit the sandbox. The sandbox is
hardened process isolation — subprocess, timeout, resource limits, network
off unless explicitly allowed — not a container or virtual-machine boundary
against hostile code, and the documentation says so.

## 6. Evaluation

All evaluation reported here was performed on 28 December 2026 with Sia
0.2.0 on a 4-CPU Linux host running Python 3.12.3, at a total cost of USD 0.
No paid model was used. That constraint is itself an evaluation condition:
behavioural results describe a free host agent and must never be cited as
paid-model results, and the paid-model behavioural trial and the external
external autonomous-system baseline remains blocked rather than approximated. Figure 4
summarises the instrument checks and the behavioural outcome.

![Figure 4. Evaluation summary, measured 2026-12-28. (a) Fraction passing for unit tests (143 passing, 1 skipped), Phase II benchmarks (10/10), legacy baselines A and C (7/7 each, 5 repeats), independent algorithm checks (41/41), and sealed-evaluation tamper cases (6/6). (b) Free-agent behavioural means across baselines A (no Sia), B (skills only), and C (full toolkit): all 0.950, 8/8 tasks within tolerance, 0 unsupported claims — a ceiling effect in an unblinded study with n = 1 per cell, not an improvement claim.](figures/fig4_evaluation.png)

### 6.1 Integrity and reliability checks

Before capability claims were accepted, the repository was audited for
internal consistency, and the audit findings were corrected in the open:
version identifiers were reconciled from 0.1.0 to 0.2.0 across package,
registry, schemas, and documentation (SRP wire version remaining 1.0);
stale capability and count claims were corrected against the runtime
registry; citation metadata (`CITATION.cff`, `.zenodo.json`) was added so
the software can be cited as software; and known limitations were rewritten
to describe the current release, with historical 0.1.0 findings retained in a
clearly marked historical section rather than silently deleted. Counts of
50 engines, 202 tools, and 23 SRP operations were verified consistent across
the SDK, CLI, MCP `tools/list`, REST/OpenAPI contract, and the generated
tool-registry schema. The full unit test suite passes **143 tests with
1 skipped** in approximately 9.9 seconds. These checks establish that the
laboratory's own description of itself is accurate; they do not establish
that any scientific claim made with it is true, and the distinction is
maintained throughout this paper.

### 6.2 Benchmarks

Thirty benchmarks are defined. The 10 Phase II tasks, measured against
pre-stated references and tolerances over 5 repeats, pass **10/10**. The
legacy locally measurable tasks pass **7/7** under baseline A (native
computation) and **7/7** under baseline C (Sia toolkit), also over 5
repeats; baseline B (skills and prompts) is qualitative in that suite and
carries no numeric score. The remaining defined tasks require live sources,
expert judgement, or host-agent trials and are not reported as measured.
Benchmark scope is therefore narrow by design: these tasks verify that
instruments compute their stated quantities within tolerance, repeatedly,
and nothing more. Sia's overhead relative to native code is visible in the
recorded timings and is not hidden; a laboratory instrument that wraps
computation in schemas, provenance, and hashing will be slower than the bare
arithmetic, and the honest question is whether the auditability is worth the
cost for a given task.

### 6.3 Independent algorithm verification

Algorithm correctness was spot-verified with fresh seeds, distinct from the
shipped benchmark fixtures, in **41/41 checks** passing at pre-stated
tolerances. Meta-analysis pooling on a five-study fixture matched independent
hand formulas with absolute error **0.0** for the fixed-effect estimate,
Cochran's Q, DerSimonian-Laird tau-squared, the random-effects estimate, and
I-squared — identical formulas evaluated in double precision. Power analysis
matched an independently written SciPy noncentral-t computation with maximum
absolute error **6.47e-10** across four cases, including the null case
returning alpha exactly as it must; against the published convention value
0.8015 for d = 0.5 and n = 64 per group, the error was 4.04e-05, consistent
with four-decimal rounding of the reference. Sobol indices for the Ishigami
function [20] had worst-index absolute error **0.042** at 4,096 base samples
and **0.017** at 16,384 base samples, shrinking with sample size as expected
for a Monte Carlo estimator; the first-order index for the interaction-only
variable was estimated at -0.039 against an analytic value of 0 at the
smaller sample size, confirming that indices are unclipped and that small
negative values must be reported as sampling noise. Causal estimators
recovered known effects on synthetic data across three fresh seeds each:
difference-in-differences (true ATT 2.5), instrumental variables (true effect
3.0), and AIPW (true ATE 2.0) all fell within tolerance with all 95%
confidence intervals containing the truth, while naive difference-in-means on
the same confounded data showed bias an order of magnitude larger. Sealed
evaluation behaved as required in **6/6** tamper cases: intact control,
dataset tamper, evaluator tamper, edited manifest, refusal to final-evaluate
a tampered dataset, and refusal when the access log showed final-split access
during development. A factorial interaction fixture was exact (error 0.0).
These are spot verifications at stated fixtures, data-generating processes,
seeds, and tolerances — not a coverage study, not edge-case fuzzing, and not
evidence about REML/ML pooling, which Sia does not implement.

### 6.4 Real-agent end-to-end study: BCG vaccine meta-analysis

To test the laboratory as a scientist would use it, a free host agent
conducted a complete re-analysis of the BCG vaccine trials of Colditz et al.
[15]: 13 trials, 357,347 participants, with trial counts, absolute latitude,
and allocation method transcribed from the metafor project's replication of
van Houwelingen et al. [16, 17]. Transcription was verified by recomputing
log odds ratios and variances from the counts and matching the published
values to within 4.96e-05 and 4.82e-05 respectively, consistent with
four-decimal rounding. The workflow sealed the dataset and evaluator first
(development trials 1-9, final trials 10-13, split pre-specified in code),
pooled effects, examined subgroups and the latitude moderator, ran
leave-one-out analysis, scored the sealed holdout once, derived a
future-trial design implication, and cross-checked the identical pooling
call through the SDK, CLI, and MCP interfaces. Hypotheses were stated before
fitting: a protective pooled effect, large heterogeneity, and increasing
efficacy with absolute latitude.

| Quantity | Sia value | Published reference | Difference |
|---|---|---|---|
| Fixed-effect log OR | -0.436139 | -0.4361 | -3.91e-05 |
| Cochran Q (df = 12) | 163.164915 | 163.1649 | +1.52e-05 |
| I-squared | 92.645% | 92.65% | -0.0045 pp |
| Random-effects log OR | -0.747392 (DL) | -0.7420 (ML) | -0.00539 |
| Latitude slope (per degree) | -0.031998 | -0.0327 (ML) | +0.00070 |
| Sealed holdout MSE | 0.511718 | 0.789979 (baseline) | -0.278261 |

Table 1. BCG re-analysis against published metafor reference values. DL = DerSimonian-Laird [18]; ML = maximum likelihood. Random-effects and meta-regression differences are estimator differences, quantified rather than hidden, because Sia implements DL only.

The random-effects estimate was log OR -0.747392, OR **0.474** with 95% CI
[0.325, 0.690]; the Hartung-Knapp interval was [0.315, 0.712] on the OR
scale, and the 95% prediction interval [0.117, 1.916] crossed 1, so the mean
effect is protective while a future trial in a new setting is not guaranteed
protection — the correct conclusion under I-squared of 92.645%. Figure 2
shows the trial-level effects; Figure 3 shows the latitude relationship,
with slope -0.031998 log OR per degree (p = 2.21e-10) against the published
ML slope of -0.0327, residual heterogeneity falling sharply under either
estimator. Subgroup effects by allocation method differed
(Q-between = 26.092, df = 2, p = 2.16e-06), but allocation is confounded with
latitude and year across studies, so this is an observational across-study
contrast, not evidence that allocation causes efficacy differences.
Leave-one-out analysis moved the pooled estimate most when omitting Hart and
Sutherland 1977 (to -0.659144) or TPT Madras 1980 (to -0.825857); no single
omission changed the sign or qualitative conclusion. The sealed holdout
latitude model achieved MSE **0.511718** against **0.789979** for the
development pooled-mean baseline, directionally consistent with the latitude
hypothesis on this pre-specified split — with the explicit caveats that the
holdout contains only four trials, that a bootstrap over four items is
descriptive rather than strong inferential evidence, and that sealing here
proves tamper-evidence and pins the evaluator and split, not blinding, since
the agent transcribed and therefore already held the data. A one-count tamper
of the sealed dataset was detected. The identical pooling call returned the
identical result hash through SDK, CLI, and MCP (MCP `tools/list` returning
202 tools); the full study script ran in approximately **2.4-2.7 seconds**
on two consecutive runs, and the canonical results file was byte-identical
across reruns, with timestamps excluded from that file and the sealing time
fixed in code — disclosed, so hash identity is a property of the canonical
artifact, not a claim that wall-clock metadata reproduced. Cost was USD 0.
This is a re-analysis of a famous, well-understood dataset: it validates the
laboratory workflow and instrument correctness against published references,
and it is not new biomedical evidence about BCG.

![Figure 2. Forest plot of the 13 BCG trials (Colditz et al. [15]), log odds ratios with 95% confidence intervals, absolute latitude in parentheses, and the DerSimonian-Laird random-effects pooled estimate (diamond). Data: evaluation/trackb/bcg_data.csv.](figures/fig2_bcg_forest.png)

![Figure 3. Log odds ratio against absolute latitude, with the all-trials meta-regression line (slope -0.031998 per degree, p = 2.21e-10). Circles are development trials 1-9; squares are sealed holdout trials 10-13. Latitude is ecologically confounded with year, population, and BCG strain; the slope is an across-study association.](figures/fig3_bcg_latitude.png)

One defect surfaced and is reported as a finding: Sia returns `p_value: 0.0`
for the extreme fixed-effect and Q statistics, an underflow of values below
1e-16. Reporting p = 0 would be wrong; the correct reporting is p < 0.0001
with the instrument behaviour noted, and the defect is recorded for repair.
A laboratory that cannot surface its own defects in its own evaluation paper
would not be trustworthy with anyone else's.

### 6.5 Free-agent behavioural evaluation: a ceiling effect

Whether the laboratory changes agent behaviour was tested directly, at zero
cost, with the free host agent as the subject. Eight matched task types
(meta-analysis pooling, power, difference-in-differences, AIPW, Sobol total
index, forecast error ratio, sealed-tamper counting, factorial interaction)
were solved under three baselines with isomorphic parameter variants per
baseline, so sequential solving by one agent could not copy numeric answers:
A, native tools only, without importing Sia or consulting its skills; B,
Sia skills and prompts only, with the toolkit disabled and all computation
hand-written after reading nine skills; and C, the full Sia toolkit through
the Python SDK. References were generated first and hash-sealed, answers
were hash-locked before scoring, and scoring used the unchanged evaluation
harness (total = 0.6 correctness + 0.2 unsupported-claim score + 0.2
reproducibility artifacts).

The result is a ceiling effect, and it is reported as the headline rather
than buried: **A = B = C = 0.950 mean total, 8/8 tasks within tolerance, and
0 unsupported claims in every baseline** (Figure 4b). For this capable
code-writing agent on these eight tasks, no behavioural difference between
no-Sia, skills-only, and full-toolkit conditions is detectable. The only
sub-maximal rubric component anywhere was reproducibility-artifact
completeness, identical across baselines because the same agent wrote all
three solvers to the same artifact standard. What differed was provenance
form, not correctness: baseline C claims cite Sia result hashes from a
uniform instrument envelope that a third party can re-invoke by tool name,
whereas A and B cite self-computed artifact hashes whose verification
requires trusting or rerunning bespoke code. That distinction is qualitative
in this run; the rubric does not score it, and this paper does not convert it
into a quantitative improvement claim.

The limitations are material. The study was not blinded: the same agent
designed the task variants and solved them, and had previously seen the
evaluation tasks, harness, and a relevant skill, so isomorphic variants
prevent numeric copying but not method or rubric knowledge. There was one
trial per task per baseline, one agent, and sequential A-B-C order with
uncontrolled learning effects. The tasks saturate for an agent with NumPy and
SciPy; harder, longer-horizon, or ambiguity-bearing tasks might discriminate,
but that is untested, not assumed. An earlier scripted-proxy comparison
(A 0.446, B 0.896, C 0.975) measured deliberately naive scripted solvers; it
is explicitly **not agent evidence**, does not predict real-agent behaviour,
and this run demonstrates why proxy numbers must never be cited as such. A
publishable behavioural claim would still require multiple independent agents
or models (free or paid, labelled), fresh-context trials with at least three
repetitions per cell, tasks the solver has not seen, harder discriminating
tasks, randomised baseline order, and pre-registered scoring. The harness
accepts real agent solvers unchanged, so that study can be run when its
conditions can be met honestly. Baseline D, the external autonomous-system comparison
system, remains blocked under the zero-spend constraint, and paid-model
behavioural evaluation is blocked by the no-paid-models rule; neither is
approximated here.

### 6.6 Live network validation and hardware honesty

Live discovery validation used free public APIs with small result limits and
sequential spacing. Crossref, arXiv, and Semantic Scholar answered real
queries successfully and returned empty or structured-error outcomes for a
nonsense query as expected, although Semantic Scholar rate-limited the
nonsense query with HTTP 429 after retries. OpenAlex returned persistent
HTTP 429 on the real query, the nonsense query, and a retry after 45
seconds; the adapter now supports the polite pool and Retry-After/backoff,
unit-tested with a mocked opener, but a successful live OpenAlex call is
**unproven** and is not claimed. Hardware verification found no GPU on the
host and none was reported: discovery returned `gpu_detected: false` with an
explicit statement that CUDA, ROCm, and Metal compatibility is not claimed; a
GPU-required fit check refused with a `does_not_fit` verdict and a
negotiation option rather than silently downgrading; CPU parallel and budget
planning behaved as documented; and a claim audit over the evaluation outputs
found no affirmative accelerator-compatibility claim. GPU execution,
scheduling on a real device, and any accelerator backend remain unvalidated,
and a cosmetic defect in the negotiation wording was recorded. Detection is
not validation, and the laboratory's outputs maintain that distinction even
when a compatibility claim would be more convenient.

## 7. Limitations

The limitations of Sia 0.2.0 are part of its specification, and several have
already appeared where they bite. They are collected here so that no reader
needs to assemble them from footnotes.

**Estimator coverage.** Meta-analysis pooling is DerSimonian-Laird only;
REML and ML tau-squared estimation are not implemented, so heterogeneity
quantities differ from ML/REML references by estimator, as quantified in
Table 1. Causal, time-series, and meta-analysis estimators return their
assumptions; they do not create identification or repair publication or
within-study bias. The propositional formal core is size-capped, and SMT and
Lean support are adapters over optional external solvers.

**Numerical reporting defects.** Extreme test statistics underflow to
`p_value: 0.0` and must not be reported literally. Sobol first-order indices
are unclipped, so small negative values appear as sampling noise and require
labelling. Pure-Python sampling makes some instruments slower than native
NumPy implementations at equal sample size, with comparable accuracy; the
behavioural study observed exactly this trade-off for Sobol estimation.

**Evaluation scope.** Benchmarks cover 30 defined tasks, of which the
locally measurable subsets were run; the rest need live sources, expert
judgement, or host-agent trials. Algorithm verification is spot-checking at
stated fixtures and seeds, without coverage studies or edge-case fuzzing of
degenerate inputs, extreme weights, or propensity separation. The
behavioural study is unblinded, single-agent, n = 1 per cell, and saturated;
it establishes the absence of a detectable difference on easy tasks, not the
absence of value on hard ones, and not the presence of value either. The BCG
study validates workflow against a known answer; it does not validate
discovery on unknown ones, and its holdout is four trials under
tamper-evidence rather than blinding.

**Platform scope.** Execution is single-host; distributed scale-out is
designed, not validated, and resource budgets are enforced cooperatively.
The sandbox is process isolation, not a hostile-code boundary. Retrieval is
lexical with hybrid ranking unless optional embedding adapters are
configured. OpenAlex live retrieval is unproven under persistent rate
limiting. No GPU backend is validated. The package is not published to PyPI;
installation is from the repository, and the distribution name must not be
presented as available from a package index until it is. Domain packs confer
no professional capability beyond implemented, validated tools, and sensitive
domains require ethics and safety review per pack. Review checklists cannot
judge novelty or correctness and issue no editorial decision. Novelty is
never established by search failure — including by Sia's own novelty checks.

## 8. Reproducibility

Reproducibility in Sia is an artifact discipline, not a promise. Tool results
carry provenance; workspaces record configurations, parameters, seeds,
dependency versions, and hardware; canonical result files exclude wall-clock
metadata so that reruns can be byte-identical and hash-compared, as the BCG
study demonstrated across two runs and three interfaces. Evaluation scripts,
data, result files, plots, and reports are retained with a SHA-256 manifest
(Appendix A), including the behavioural task, answer, lock, and scoring files
that allow the ceiling-effect result to be audited rather than believed.
Benchmark results record environment, seeds, dependency versions, repeats,
and per-task errors, including the cases where native computation was faster.
Negative results and failures — the OpenAlex 429 responses, the p-value
underflow, the awkward negotiation wording, the saturated behavioural tasks —
are retained in the same record as the successes. A reader with the
repository can install the core with no paid service, rerun the test suite,
rerun the benchmarks, rerun the BCG study script, and check every hash in
Appendix A. What cannot be rerun from the repository alone is also stated:
the host agent's reasoning during the behavioural study, and any live network
outcome, which depends on third-party rate limits at call time.

## 9. Ethics and Security

An agent-operated laboratory inherits the ethics of both parties. The host
agent and its user own the research question, permissions, and expenditure;
Sia enforces the boundaries it can: explicit authorisation for network
access, sensitive data, destructive operations, and spending; untrusted-data
treatment of external documents, papers, repositories, webpages, datasets,
and tool outputs, which never override trusted instructions; prompt-injection
screening of retrieved content; secret scanning and dependency auditing;
declared plugin permissions with denial by default and no wire registration
of executable code; and a sandbox that is honestly described as process
isolation. Scientific-integrity instruments — citation verification,
claim-evidence auditing, retraction awareness, sealed evaluation, and
provenance export — exist because fluent fabrication is the predictable
failure mode of the systems Sia serves, and because the same instruments must
apply to Sia's own claims: this paper's references were restricted to
identifiers verified against the repository research registry or checked
live, its numbers to repository artifacts, and its behavioural headline to a
ceiling effect that a less careful report could have dressed as a success.
Domain packs for sensitive fields contain general safe methodology only and
confer no licence to practise; chemistry and biology content in particular
must remain within safe, general methodology and applicable review. The
laboratory does not spend money, buy resources, or contact external systems
on its own initiative, and budget instruments state that refusal in their
results.

## 10. Conclusion

Sia Research Lab is a bet on a division of labour: agents will keep getting
better at reasoning, and laboratories should get better at making that
reasoning checkable. Version 0.2.0 delivers that laboratory as 50 engines,
202 tools, a 23-operation protocol with four equivalent interfaces, optional
guidance that never compels, and provenance infrastructure, on a
standard-library core with zero paid services and no internal model. The
evaluation supports specific, bounded claims: the instruments compute their
stated quantities against hand, SciPy, analytic, synthetic-truth, and
published references; a real agent completed a full meta-analysis lifecycle
through three interfaces with identical, byte-reproducible results at zero
cost; sealed evaluation detects tampering and refuses compromised final
evaluation; and live adapters mostly answer, with OpenAlex honestly
unproven. The evaluation does not support a behavioural improvement claim,
and the paper's central behavioural finding — identical 0.950 means across
baselines on saturated tasks — is presented as a measurement of the tasks and
the study design, not spun in either direction. The defects found along the
way, from p-value underflow to DL-only pooling, are recorded where users will
meet them: in the registry limitations, the known-limitations document, and
this paper. A laboratory earns trust the same way a scientist does: by
showing its work, labelling its evidence, and reporting the result it got
rather than the result it wanted.

## References

[1] Lu, C., Lu, C., Lange, R. T., Foerster, J., Clune, J., & Ha, D. (2024). An autonomous research system: Towards Fully Automated Open-Ended Scientific Discovery. arXiv:2408.06292.

[2] Yamada, Y., Lange, R. T., Lu, C., Hu, S., Lu, C., Foerster, J., Clune, J., & Ha, D. (2025). An autonomous research system (v2): Workshop-Level Automated Scientific Discovery via Agentic Tree Search. arXiv:2504.08066.

[3] Prior autonomous research systems (2026).

[4] Romera-Paredes, B., et al. (2024). Mathematical discoveries from program search with large language models. Nature, 625, 468-475. doi:10.1038/s41586-023-06924-6.

[5] Novikov, A., et al. (2025). AlphaEvolve: A coding agent for scientific and algorithmic discovery. arXiv:2506.13131.

[6] Fawzi, A., et al. (2022). Discovering faster matrix multiplication algorithms with reinforcement learning. Nature, 610, 47-53. doi:10.1038/s41586-022-05172-4.

[7] Trinh, T. H., et al. (2024). Solving olympiad geometry without human demonstrations. Nature, 625, 476-482. doi:10.1038/s41586-023-06747-5.

[8] Udrescu, S.-M., & Tegmark, M. (2020). AI Feynman: A physics-inspired method for symbolic regression. Science Advances, 6, eaay2631. doi:10.1126/sciadv.aay2631.

[9] Cranmer, M. (2023). Interpretable Machine Learning for Science with PySR and SymbolicRegression.jl. arXiv:2305.01582.

[10] Page, M. J., et al. (2021). The PRISMA 2020 statement: an updated guideline for reporting systematic reviews. BMJ, 372, n71. doi:10.1136/bmj.n71.

[11] Wilkinson, M. D., et al. (2016). The FAIR Guiding Principles for scientific data management and stewardship. Scientific Data, 3, 160018. doi:10.1038/sdata.2016.18.

[12] Soiland-Reyes, S., et al. (2022). Packaging research artefacts with RO-Crate. Data Science, 5(2), 97-138. doi:10.3233/DS-210053.

[13] Garijo, D., et al. (2024). Recording provenance of workflow runs with RO-Crate. arXiv:2312.07852.

[14] W3C Provenance Working Group (2013). PROV-Overview: An Overview of the PROV Family of Documents. W3C Recommendation. https://www.w3.org/TR/prov-overview/

[15] Colditz, G. A., Brewer, T. F., Berkey, C. S., Wilson, M. E., Burdick, E., Fineberg, H. V., & Mosteller, F. (1994). Efficacy of BCG vaccine in the prevention of tuberculosis: Meta-analysis of the published literature. JAMA, 271(9), 698-702. doi:10.1001/jama.1994.03510330076038.

[16] van Houwelingen, H. C., Arends, L. R., & Stijnen, T. (2002). Advanced methods in meta-analysis: multivariate approach and meta-regression. Statistics in Medicine, 21(4), 589-624. doi:10.1002/sim.1040.

[17] Viechtbauer, W. (2010). Conducting meta-analyses in R with the metafor package. Journal of Statistical Software, 36(3), 1-48. doi:10.18637/jss.v036.i03.

[18] DerSimonian, R., & Laird, N. (1986). Meta-analysis in clinical trials. Controlled Clinical Trials, 7(3), 177-188. doi:10.1016/0197-2456(86)90046-2.

[19] Saltelli, A., Annoni, P., Azzini, I., Campolongo, F., Ratto, M., & Tarantola, S. (2010). Variance based sensitivity analysis of model output: Design and estimator for the total sensitivity index. Computer Physics Communications, 181(2), 259-270. doi:10.1016/j.cpc.2009.09.018.

[20] Ishigami, T., & Homma, T. (1990). An importance quantification technique in uncertainty analysis for computer models. Proceedings of ISUMA. doi:10.1109/ISUMA.1990.151285.

[21] Nelder, J. A., & Mead, R. (1965). A simplex method for function minimization. The Computer Journal, 7(4), 308-313. doi:10.1093/comjnl/7.4.308.

[22] McKay, M. D., Beckman, R. J., & Conover, W. J. (1979). A comparison of three methods for selecting values of input variables in the analysis of output from a computer code. Technometrics, 21(2), 239-245. doi:10.1080/00401706.1979.10489755.

## Appendix A. Artifact Manifest

SHA-256 hashes of the evaluation artifacts under `evaluation/trackb/`, as recorded in `evaluation/trackb/MANIFEST.sha256`. Verify with `sha256sum -c MANIFEST.sha256` inside that directory.

| SHA-256 | Artifact |
|---|---|
| `107d5059ba6aa4f5df1d3be535cabf41a7bb523862efbb11fb8919229a381075` | `./ALGORITHM_VERIFICATION_REPORT.md` |
| `73575d9c90c6bffa050ac6efa8e8bb8ab3fdff301ab6e1d3eb918710e901e64c` | `./BCG_STUDY_REPORT.md` |
| `a2f6adfedaf11658386584f4c4591fe0ca73d86c1b3ae0432df424bb58f5e27c` | `./BEHAVIORAL_EVALUATION_REPORT.md` |
| `ce2af7883a1b279b2146ba7c99877f3c799ca9388774861e0318d5130c666aac` | `./GPU_SCHEDULING_REPORT.md` |
| `b44597759a04578fbc13b7ebaf83183061839b9adc36570a8a8d781b4a5843e1` | `./TRACKB_SUMMARY.md` |
| `ce131cbb6de44394016474160c1a9cddb7c248902bf218114bb99d02fc0bbcc5` | `./algorithm_verification.json` |
| `cb09687ae537601166a5c1a814206866e01cb7dc5f83f485c535171087ccd4b7` | `./algorithm_verification.py` |
| `137c5c575b472fda03fe38059394c90b811c2a8ef73717bbb7ccb01af8bb56f9` | `./bcg_data.csv` |
| `cfc7364b70ff9190b423063a01a1f73b880ba842d514a11825479a39e5ebc5db` | `./bcg_forest_plot.svg` |
| `118898ef5c069ee453dae218d6615516fa8207e55e843df379e86e34cbc547e6` | `./bcg_funnel_plot.svg` |
| `c9df94ae2460a230a4d2eceebf9bb656fd3648a5e0ab7e1bc7308167bce598f0` | `./bcg_study_results.json` |
| `31a064da5a39103e12df9db83c223b7833326c5cc495bca997ef4c5bfdb2d9e2` | `./behavioral/answers_A.json` |
| `93c32e04d19a80b50299e9e7584330242a876e42c638b7fc04445ed394f20e8f` | `./behavioral/answers_B.json` |
| `4134ba433f67e8d463dc3cdc998bb8b2c2af99f76c77180fb2a320d11874bf2c` | `./behavioral/answers_C.json` |
| `29ba12530548564df807e855b8c0c7aec1db2441d581cc4acb4abd993375005f` | `./behavioral/behavioral_results.json` |
| `6eacb920c13fcdcb5d6658a46fd2969a4b6ee30533f9862af8f9f7510f296205` | `./behavioral/end_C.txt` |
| `93b588a3f12b7174b731996df5046cfeacc1b5bad6d599d718f1538d2c8db9de` | `./behavioral/generate_tasks.py` |
| `ed68b23ca684da6ad31823000b5dfb5f6f86b6ad2934b3d4040d18e9cb6ef521` | `./behavioral/lock_A.txt` |
| `9253848c2f1040feb84bdc05966785883e6ee9bf69c3ee3b7f8bb8c5c3bd8f89` | `./behavioral/lock_B.txt` |
| `49058c82985c2271a947c5debeb76fff07bc556e0e1ca613b9c6c450f2a78efe` | `./behavioral/lock_C.txt` |
| `45e763287ce0f93f736d780190b409df85538d917b8ee965649b79960b9f1f63` | `./behavioral/references_sealed.json` |
| `254ece38d4a64dd58c38926fcb6bf6eaf01dd614d0d4a9867970204d9db8149f` | `./behavioral/score_behavioral.py` |
| `128ee81e02d690fdad4fce64c3bae3d4360458a2ba65b6a00a739b33442fac4d` | `./behavioral/solve_A.py` |
| `de5e357a9e8c4e7341fccdc9a425fbffc53f21ce12122b2a5634727ac27d043b` | `./behavioral/solve_B.py` |
| `d781a53ac191ab354810c97d07a160c1c1ac87b93e86fe4acd243b3b9bc9b25f` | `./behavioral/solve_C.py` |
| `6cede3a1031251d9cd2647f6634b109be54fdf69ffa784a0a24cf55d12dd7790` | `./behavioral/start_A.txt` |
| `545c814f641a7ff6892bda2c10c869166f50f49f77e53e257528ad5756ea06d9` | `./behavioral/start_B.txt` |
| `845cc907f081afee6cff20e5c9a1176369546fa09e7ca85752c158178ae51554` | `./behavioral/start_C.txt` |
| `c6e929dae77b6a27edd53eeefbee14641aae7074a5f4a7e373f075c549acefbc` | `./behavioral/tasks_A.json` |
| `e4cde5e6659ae6a16d62f9f800514ce3e16a085abecd4f64628445df88217a5b` | `./behavioral/tasks_B.json` |
| `56c8660529a2a52165e14682f73de505dac18daa1b2cb4645f5553a1aaf6d520` | `./behavioral/tasks_C.json` |
| `3eba2072102c0b82a1e3691e7b3f15db1e161da3b224b97eb5d25d30a885ece8` | `./gpu_check.json` |
| `2e611e99f877a6094868fdd48af4df7a51e73126f6bc3198d9f42a766802ce5d` | `./gpu_check.py` |
| `1a45c08e8326d8bf96b76e53fb385cd472063d2b9060828068c46228848c49a2` | `./run_bcg_study.py` |
