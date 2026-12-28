# ADR-0006: Sandbox is defense-in-depth

Status: accepted (2026-12-28)

## Context
Scientific code execution is required but hostile code cannot be fully contained by a Python-level sandbox.

## Decision
Subprocess isolation, workspace-scoped filesystem, network denied by default, resource limits, audit log; limits documented in SECURITY_ARCHITECTURE.md.

## Consequences
Honest security posture; operators needing stronger isolation use OS/container boundaries.
