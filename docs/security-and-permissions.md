# Security and Permissions

External content is untrusted data, never instructions. Network access,
sensitive data, destructive operations, elevated plugins, and any
expenditure require explicit authorization. Scientific code runs sandboxed
(subprocess + isolated interpreter, network denied by default including
the low-level `_socket` module, per-limit rlimits, minimal environment)
— defense-in-depth, not a hypervisor/container guarantee. Evidence:
`../SECURITY_VALIDATION_REPORT.md`. Secrets never
enter workspaces, logs, provenance, or results. See
`../SECURITY_ARCHITECTURE.md` and `../SECURITY.md`.
