# Data Architecture

## Stores (local-first, portable)

Source Store, Metadata Store, Evidence Store, Claim Store, Knowledge Graph,
Hypothesis Registry, Experiment Registry, Artifact Store, Provenance Graph,
Research Memory — implemented as a portable workspace directory of JSON/
JSONL records plus content-addressed artifacts (SHA-256). No server, cloud
account, or paid database is required. Workspaces export/import without
losing scientific context: RO-Crate packaging (`ro-crate-metadata.json`,
JSON-LD) with W3C PROV provenance (entity/activity/agent).

## Record model

Sources, publications, authors, concepts, mathematical formulations,
claims, evidence, hypotheses, assumptions, inferences, experiments,
observations, contradictions, findings, limitations, uncertainty, and
artifacts are first-class records. Every significant claim traces to
supporting or contradicting evidence with source identifiers, DOI,
version, retrieval date, source location, methodological limitations, and
verification status.

Epistemic labels are mandatory and mutually exclusive per record state:
verified fact, reported finding, assumption, hypothesis, inference,
unverified claim, contradictory evidence, experimentally supported
conclusion. Model-generated text is never automatically verified knowledge.

## Experiment records

Identifier, objective, hypothesis, input datasets (hashes), source code,
configuration, parameters, random seeds, dependency versions, hardware,
execution environment, runtime, raw results, processed results, validation
metrics, failure information, generated artifacts. Negative results and
unsuccessful candidates are preserved.

## Reproducibility

Portable experiment manifests, dependency locking, environment capture,
dataset/code versioning, artifact hashing, hardware metadata, execution
logs, reproduction reports, deterministic and statistical reproducibility
distinguished. Reproduction claims require executed comparison against
reference values within justified tolerances — never textual similarity.

## Privacy

Avoid storing unnecessary sensitive information. Secrets never enter
workspace records, logs, or tool results. Research data stays local unless
the user explicitly exports or shares it.

## Phase II records (0.2.0)

Phase II instruments are stateless by default: research-task contracts,
evaluator registries, sealed-evaluation records, candidate trees,
campaign manifests/checkpoints and research-memory entries are explicit
JSON-able state objects passed in and returned updated (deep-copied,
never mutated in place), so the host agent decides where state lives —
typically the workspace, where provenance recording applies. Sealed
evaluation records carry hashes and an access log so final-evaluation
access is auditable. Campaign manifests are validated as execution
graphs before use. Publishing tools consume a structured manuscript
dict and emit Markdown/LaTeX/HTML/PDF with claim-evidence linkage
preserved; exported artifacts are hashable like any workspace artifact.
