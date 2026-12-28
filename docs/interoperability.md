# Interoperability — Sia 1.0


**Current release:** Sia 1.0.0 — 50 engines, 210 tools, 29 SRP
operations, 37 skills, 29 prompts. Statements below labelled 0.3.0
are the historical baseline evidence and are kept as such.

**Author:** Yusuf Hany (Yuhan Labs)
**Baseline:** Sia 0.3.0 / SRP 1.0. Items marked *backlog* are not
implemented and must not be described as capabilities in 1.0 material
unless they ship and are tested before freeze.

Sia's interoperability strategy is to reuse established standards
instead of inventing transport or packaging: JSON Schema and OpenAPI
for contracts, MCP for tool exposure, W3C PROV for provenance, and
RO-Crate for research-object packaging. One protocol (SRP) carries
identical semantics over every interface.

## 1. The Sia Research Protocol (SRP 1.0)

SRP is a versioned, open, machine-readable research protocol over JSON.
In-process SDK calls, CLI invocations, MCP JSON-RPC and REST all carry
the same operation semantics. SRP 1.0 defines 23 operations:

- Discovery: `sia.capabilities.list`, `sia.engines.list`,
  `sia.engines.describe`, `sia.tools.list`, `sia.tools.describe`,
  `sia.skills.list`, `sia.skills.load`, `sia.prompts.list`,
  `sia.prompts.get`
- Invocation: `sia.tools.invoke`
- Workspace lifecycle: `sia.workspace.create`, `sia.workspace.open`
- Execution graphs: `sia.graph.create`, `sia.graph.update`,
  `sia.graph.execute`, `sia.execution.status`, `sia.execution.cancel`,
  `sia.execution.resume`
- Evidence and artifacts: `sia.evidence.query`, `sia.artifacts.export`
- Resources, plugins, validation: `sia.resources.inspect`,
  `sia.plugins.register`, `sia.validation.run`

Versioning rules: package version and SRP `protocol_version` are
independent — new tools do not change the wire protocol. Same-major
protocol versions are accepted; unknown major versions are rejected
with a structured version-mismatch error, never silently reinterpreted.
Every request carries an operation, parameters, an optional request
identifier and a protocol version; every response carries success or a
structured error (code, message, details) plus provenance.

Every tool declares a unique identifier, version, scientific purpose,
input and output schemas, dependencies, permissions (filesystem,
network, compute), resource requirements, execution characteristics,
limitations, validation methods, provenance behaviour and failure
conditions. Inputs and outputs are schema-validated at tool boundaries;
artifact passing is by SHA-256 content hash.

Two protocol-level safety decisions bound interoperability claims:

- `sia.plugins.register` over the wire is refused by design, because
  plugins carry executable handlers. Plugins register only through the
  Python SDK with declared permissions. Declared permissions gate
  invocation, not capability, so plugins remain trusted code.
- Permissions asserted in a request are a cooperative contract, not
  authentication. REST binds to localhost by default with an optional
  shared-secret token; exposing it beyond localhost requires a real
  reverse proxy with TLS and identity, which Sia does not provide.

## 2. Interface equivalence (measured at 0.3.0)

Interface equivalence was tested directly in Phase III: 19/19 checks
passed. The same BCG meta-analysis pooling call through the Python SDK,
CLI subprocess, MCP stdio subprocess, REST and SRP-over-REST produced
an identical result SHA-256 on all five paths, with identical
provenance parameter/result hashes and envelope key sets. The tool
catalogue was identical across MCP and REST (202 tools), every MCP
input schema equalled the registry schema, and the same invalid input
produced the same validation error on each interface. Oversized REST
bodies, unknown tools/routes, permission denial and protocol-version
rejection behaved as specified.

Structural caveat, to be repeated in 1.0 documentation: all interfaces
share one in-process registry implementation, so equivalence proven
here is transport, schema, error and provenance mapping — not
independent reimplementation. Latency differed materially at 0.3.0
(SDK 49 ms, REST 269 ms, CLI subprocess 1.19 s, MCP subprocess 2.08 s
for the reference call) because subprocess interfaces pay cold-import
cost per invocation. No streaming or progress events exist on any
interface; MCP is stdio-only.

**1.0 gate:** rerun the equivalence suite against the frozen build and
quote its result; do not carry the 19/19 figure forward as a 1.0
measurement.

## 3. Machine-readable contracts

Authoritative contracts shipped with the repository (0.3.0 paths;
confirm at freeze):

- `PROTOCOL_SPECIFICATION.md` — SRP operation semantics.
- `schemas/openapi.json` — REST contract.
- `schemas/srp-request.schema.json` — SRP request envelope schema.
- `schemas/tool-registry.json` — full tool catalogue with schemas and
  per-tool validation status mirrored from the capability matrix.
- Registry JSON files for algorithms, technologies, skills, prompts
  and research methods, plus `REQUIREMENTS_TRACEABILITY.json` and
  `IMPLEMENTATION_BACKLOG.json`.

Consumers should discover the catalogue at runtime
(`sia.capabilities.list`, `sia.tools.list`) rather than hard-coding it;
the schema files are for offline contract checking and code generation.

## 4. Provenance and packaging interchange

- **W3C PROV:** workspaces and study packages export PROV-JSON naming
  the host agent as scientist and Sia as laboratory.
- **RO-Crate 1.1:** export passed 6/6 structural checks at 0.3.0
  (context, metadata descriptor, conformsTo, root Dataset, hasPart,
  artifact entity). Known gaps: no preview HTML (optional), no
  contextual entities (Person, Organization, SoftwareApplication), the
  sha256 property is a Sia extension, and the reference validator was
  not run because it is not installed. *Backlog:* contextual entities
  plus reference-validator checking.
- **Hash manifests:** every study package carries a SHA-256 manifest of
  its files (except the manifest itself) and per-file hashes in the
  RO-Crate export. The format-neutral provenance benchmark at 0.3.0
  showed plain files plus SHA256SUMS match Sia on tamper detection and
  cause identification (8/8 both; audit completeness 10/10 Sia vs
  9/10 plain-plus-hashes): the active ingredient is hashing discipline,
  not the Sia format, and interoperability documentation must say so.
- **Workspace portability:** workspaces are directories of JSON/JSONL
  plus artifacts with SHA-256 hashes, exportable and hash-verified on
  import; no server or cloud account is required. 0.1.0/0.2.0/0.3.0
  workspaces remain compatible under SRP 1.0.

## 5. Notebook and document interchange

- A two-cell notebook (markdown plus an SDK call) round-tripped through
  nbformat 5.9.1 at 0.3.0. That tests the notebook **file format** as
  an interchange surface, not JupyterLab, kernels or execution. Sia
  has no notebook UI; notebooks call the SDK.
- Publishing instruments export Markdown, HTML, LaTeX and PDF, with
  BibTeX parse/generate, citation and claim–evidence audits, tables,
  figures and a reproducibility appendix.

## 6. External adapters (edge of the system)

Adapters sit behind explicit permission, with rate-limit, licence and
rights handling, and return structured unavailable results rather than
fabricated output when the external capability is absent.

| Adapter family | Interoperability contract | 0.3.0 live status |
|---|---|---|
| Crossref, arXiv | Literature search with provenance (source, query, retrieval time, HTTP status, cache status, attempts, rate-limit headers) | Answered live |
| OpenAlex, Semantic Scholar | Same contract; optional caller API key as header only, never in URLs/provenance/cache keys | HTTP 429 keyless in evaluation environment; keyed success unproven |
| SMT-LIB / Lean | Generate/validate/solve and proof checking via optional external solvers | Structured `unavailable` when solvers absent; not a proof |
| NumPy / SciPy / SymPy | Optional accelerators or labelled backends, detected at runtime | Present as references/backends; core works without them |
| GPU stacks | Hardware discovery and workload-fit checks only | No CUDA/ROCm/Metal execution validated or claimed |

Deduplication canonicalises DOIs, arXiv identifiers and titles with
merged-from provenance. DOI resolution checks bibliographic match and
classifies retraction/correction signals; absence of a signal is never
proof of no retraction. Local retrieval is lexical (TF-IDF/BM25) plus
hybrid ranking and an opt-in corpus-local latent semantic analysis,
labelled as such — not a pretrained embedding.

## 7. Interoperability backlog (not implemented)

In priority order, from the 0.3.0 comparative evaluation:

1. Snakemake/DVC export of a Sia execution graph, tested head-to-head
   on one pipeline task.
2. An MLflow run-logging adapter.
3. RO-Crate contextual entities plus reference-validator checking.
4. A PySR optional adapter behind the existing symbolic-regression
   interface.
5. Multiprocessing executor for in-process CPU-bound tools (thread
   parallelism measured 0.94x under the GIL at 0.3.0; subprocess
   parallelism reached 3.70x on 4 vCPUs for sleeping nodes).
6. Container/HPC-scheduler execution validation on hardware that has
   them; ARM64/macOS/Windows test coverage (resource limits are
   POSIX-only).

None of these may appear in 1.0 capability lists until implemented,
tested, and recorded in the capability matrix with its validation
classification.
