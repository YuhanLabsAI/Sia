# ADR-0005: Adapters at the edge, explicit permission

Status: accepted (2026-12-28)

## Context
Scholarly sources, provers, GPU stacks, and copyleft tools carry terms, cost, and risk.

## Decision
All external/heavy/copyleft capability sits behind explicit-permission adapters with rate-limit, licence, and rights handling; never bundled by default.

## Consequences
Core stays clean and local-first; adapter depth grows incrementally with validation.
