# Security Architecture

Threat model: untrusted external content (papers, webpages, repositories,
datasets, tool outputs), untrusted scientific code, malicious or careless
plugins, credential leakage, supply-chain compromise, and resource abuse.
The host agent and user are trusted principals; everything retrieved is
data, never instructions.

Controls:

- **Sandboxed execution** for scientific code: subprocess isolation,
  filesystem permission boundaries (workspace-scoped), network denied by
  default, CPU/memory/time limits, explicit permission grants, audit log.
  Honest limit: a Python-level sandbox is defense-in-depth, not a
  hypervisor; hostile code with execution access must be treated as
  capable of escape attempts, so permissions stay minimal and reviewed.
- **Prompt-injection resistance:** external content is fenced as data in
  every interface; tool results cannot change permissions, objectives, or
  instructions.
- **Authorization gates:** network access, sensitive data, destructive
  operations, plugin registration with elevated permissions, and any
  expenditure require explicit user authorization.
- **Credential protection:** secrets are never stored in workspaces, logs,
  provenance, or results; adapters receive credentials only through
  user-configured channels.
- **Supply chain:** stdlib-only core; optional dependencies pinned and
  licence-audited (`LICENSE_AUDIT.md`); artifact integrity by SHA-256;
  dependency verification before adoption.
- **Research ethics:** sensitive-domain controls in domain packs; no
  assistance with fraud, data theft, or bypassing access restrictions;
  legal attribution and licence notices preserved.
- **Safe failure:** structured errors, no fabricated fallbacks, partial
  results labelled partial.

## Phase II hardening (0.2.0)

Evidence and residual limits: `SECURITY_VALIDATION_REPORT.md`. Summary:
the sandbox `_socket` bypass is closed (both `socket` and the low-level
`_socket` module are blocked in the prelude), sandbox network requires
explicit network permission (sandbox permission alone is not enough),
rlimits are applied independently per limit (CPU, address space,
open files, file size, core dumps off) so one failure cannot silently
drop the rest, timeout/memory inputs are range-validated, and the
subprocess runs with an isolated interpreter (`-I`), a minimal
environment and a temporary working directory. New security tools:
secret scan, dependency audit, prompt-injection screen, artifact
integrity, sandbox audit probes. Retrieval adapters honour
Retry-After/backoff and attach provenance; the OpenAlex adapter
supports the polite pool (`mailto`) and never invents an identity.
Residual limit unchanged: process isolation is defense-in-depth, not a
container/VM boundary against hostile code.

## 1.0 hardening (2026-12-28)

Full threat model: `SECURITY_THREAT_MODEL.md`; probes:
`evaluation/srp1/SECURITY_PROBE_RESULTS.json` (18/19 pass, one
documented residual). Headlines: symbolic-expression code execution
via `sympify` fixed with an AST-whitelist parser; sandboxed code is
bubblewrap-namespace confined (filesystem/network) where available
with honest downgrade reporting and a `confinement="required"` mode;
literature adapters enforce an HTTPS host allowlist including
redirects (SSRF); workspace/checkpoint/graph tampering is detected
by SHA-256 manifests and refused; REST refuses non-loopback binds
without a token. Residuals kept explicit: plugins are trusted
in-process code, namespaces are not a VM, hashes detect tampering
but do not authenticate origin.
