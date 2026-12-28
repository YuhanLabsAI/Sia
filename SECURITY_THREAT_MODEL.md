# Security Threat Model — Sia Research Lab 1.0

Evidence: `evaluation/srp1/run_security_probes.py` →
`evaluation/srp1/SECURITY_PROBE_RESULTS.json` (18/19 probes pass; the
one failure is a documented residual, kept visible), plus
`tests/test_srp1_interfaces.py`. No absolute safety claim is made.

## Principals and trust boundaries

- **Trusted**: the user, the host agent acting for them, code the
  user explicitly registers as a plugin, the Sia package itself.
- **Untrusted**: everything retrieved (papers, webpages, datasets,
  tool outputs, archives, checkpoint/workspace files from elsewhere),
  scientific code submitted to the sandbox, network responses,
  other local processes/users on a shared machine.
- Retrieved content is data, never instructions. It cannot change
  permissions, objectives or tool selection; the host agent decides.

## Threats, controls, residuals

### T1. Code execution through expression parsers — FIXED (was critical)
SymPy's `sympify()` evaluates Python. Probed pre-1.0:
`sia.symbolic.compute` with `__import__('os').getcwd()` executed
in-process, bypassing permissions and the sandbox; integration
bounds in the formal-extensions tool were likewise unvalidated.
Control: all symbolic parsing now builds SymPy objects from an
AST whitelist (`compute.parse_sympy_expr`) — no attributes,
subscripts, string constants, undeclared names, or calls beyond
known math functions; exponent magnitude, expression length/node
count and series/diff order are bounded. Numeric expressions are
validated node-by-node before compilation to a code object with no
builtins. Probes: 4/4 injection attempts rejected.

### T2. Sandbox escape — CONFINED where the OS allows, honestly reported
Pre-1.0 the sandbox was process-only: code could read/write the
host filesystem (documented expected-fail probes). 1.0 adds
bubblewrap user/mount/pid/ipc/uts namespaces (network namespace
unless explicitly allowed): only a scratch `/work`, a read-only
system tree, and explicitly granted `read_paths`/`write_paths` are
visible; environment is scrubbed; CPU/memory/file-size/open-file/
process rlimits apply; stdout is capped via a file outside the
bound tree; result-marker forgery is defeated (last marker wins).
`confinement="required"` refuses to run without OS confinement;
`auto` falls back to process-only only with an explicit
`confinement_downgrade` reason in the result — never silently.
Residuals: namespaces are not a VM (kernel exploits, side
channels); `ctypes` is loadable inside the namespace (syscall
surface, but fs/net confined); granted paths are fully exposed to
the code; on systems without bubblewrap/user-namespaces the
fallback is process-only and must be treated as host-user code
execution. Mounting `/proc` is refused in some container runtimes,
so the sandbox exposes an empty `/proc` rather than the host's.

### T3. SSRF through literature adapters
Adapters construct URLs to fixed scholarly hosts, but redirects
were followed anywhere. Control: HTTPS + host allowlist
(OpenAlex/Crossref/arXiv/Semantic Scholar), redirect re-validation,
embedded-credential URLs refused, response size capped, retry/
Retry-After honoured with a wait cap. Residual: DNS rebinding
TOCTOU between validation and connect; the allowlisted hostnames
are the boundary.

### T4. Archive / workspace tampering
Zip import rejects traversal, symlink/device/fifo members,
duplicate members, >10,000 members and >512 MiB expansion, and
removes partial output on failure. Artifact names are plain
filenames; writing through a symlinked artifact is refused;
export skips symlinks and refuses destinations inside the
workspace. A tampered workspace index (artifact names escaping
`artifacts/`) is rejected on open. Checkpoints and graph
checkpoints carry SHA-256 manifests; restore/resume verify before
applying and refuse tampered state. Residual: hashes detect
tampering, they do not authenticate origin — a wholly fabricated
workspace/checkpoint with self-consistent hashes is accepted.
Sign workspaces externally if origin authentication matters.

### T5. Remote / multi-user exposure (REST, MCP, CLI)
REST binds loopback by default; non-loopback without
`$SIA_REST_TOKEN` is refused (explicit override flag exists and is
labelled unsafe). Token compare is constant-time and crash-safe.
Body size cap, socket timeout, bounded handler threads,
TCP_NODELAY, security headers, structured 405s. Residuals: no TLS,
rate limiting or per-user identity; shared-token auth only;
in-request permissions are caller-asserted on every interface.
CLI/MCP inherit OS-user privileges — anyone who can run them is
the user. MCP malformed input yields JSON-RPC errors, not crashes.

### T6. Plugin trust — DOCUMENTED RESIDUAL (expected-fail probe)
Plugin handlers run in-process with full host privileges. Declared
permissions gate *invocation*, they do not sandbox the handler
(probed: a compute-only plugin read a host file). Only register
plugins trusted as code. Wire registration is refused by design,
so this requires local code access already.

### T7. Resource abuse / denial of service
Bounds: SRP params 10 MiB/depth 100, REST body 10 MiB, graph
10,000 nodes / 32 workers / repeat ≤1000, sandbox timeout ≤300 s,
memory 16 MiB–16 GiB, code ≤1 MiB, expression ≤2000 chars/500
nodes, integration n ≤2,000,000, archive caps above, MCP message
≤16 MiB. Residual: individual tools can still be expensive within
their bounds; there is no global rate limiter or cost accounting
in 1.0 — the host agent/operator owns budgets.

### T8. Credential leakage
Adapter keys come from environment variables, are sent as headers
(never URLs), are stripped from cache keys/records, and secret-scan
tooling redacts findings. Sandbox environment is scrubbed to a
whitelist. Workspace/provenance records store hashes, not payloads
or secrets. Residual: a host agent that pastes a secret into tool
params will have its hash (not value) in provenance; the value
itself transits the chosen interface — don't.

### T9. Supply chain
Core is standard-library only (zero mandatory dependencies, zero
paid services, no internal LLM). Optional numpy/scipy/sympy are
lazily imported and version-reported from distribution metadata.
Schemas are generated from the live registry and drift-tested.
Residual: no signed releases/SBOM in 1.0; verify the repository
and commit you install from.

## Out of scope
Host OS compromise, a malicious host agent/user (they are the
principal), physical access, and scientific correctness of results
(see validation reports — security controls do not make a result
true).
