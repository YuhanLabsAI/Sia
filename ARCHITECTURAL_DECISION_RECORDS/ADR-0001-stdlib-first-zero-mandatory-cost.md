# ADR-0001: Stdlib-first core, zero mandatory cost

Status: accepted (2026-12-28)

## Context
Core must install and run anywhere with no paid service, model, or third-party dependency.

## Decision
Python standard library only in core; NumPy/SciPy/SymPy optional runtime-detected accelerators; every tool has a stdlib path or honest capability-unavailable.

## Consequences
Maximum portability and zero mandatory spend; some tools are slower or reduced without optional libraries, and that is reported, never hidden.
