# Security Policy

Sia is local-first and makes no network calls in core operation. Network
adapters (scholarly sources, external services) require explicit user
authorization, respect provider rate limits and terms, and treat all
retrieved content as untrusted data that can never override trusted
instructions or permissions (prompt-injection resistance).

- Scientific code execution is sandboxed with filesystem/network permission
  boundaries, resource limits, timeouts, and audit logging. The sandbox is
  defense-in-depth, not a guarantee against a determined attacker with code
  execution; see `SECURITY_ARCHITECTURE.md` for exact limits.
- No credentials, secrets, private research data, or restricted materials
  may be committed to this repository. Secrets are never logged or returned
  in tool results.
- Dependencies: core is Python standard library only. Optional dependencies
  and adapters are pinned and licence-audited before adoption
  (`TECHNOLOGY_REGISTRY.json`, `LICENSE_AUDIT.md`).
- Artifact integrity is verified by SHA-256 content hashing.
- Report vulnerabilities privately through GitHub's private
  vulnerability reporting for https://github.com/YuhanLabsAI/Sia
  (Security tab) if enabled, or by contacting the repository owner
  through GitHub; do not open public issues with exploit details until
  a fix exists.

## Supported versions

| Version | Supported |
|---|---|
| 0.2.x | Yes |
| 0.1.x | No — upgrade to 0.2.0 (backward compatible; SRP protocol_version stays 1.0) |
