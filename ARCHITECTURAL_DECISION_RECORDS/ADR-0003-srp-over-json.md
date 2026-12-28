# ADR-0003: SRP as one JSON operation contract

Status: accepted (2026-12-28)

## Context
SDK/CLI/MCP/REST must not drift into different semantics.

## Decision
Versioned SRP operations with JSON Schema contracts under every interface; structured errors; capability negotiation.

## Consequences
One contract to test; transport features (streaming etc.) map onto SRP execution operations.
