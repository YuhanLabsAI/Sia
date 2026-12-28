# Contributing to Sia

Sia is Apache-2.0 and public at https://github.com/YuhanLabsAI/Sia.
Contributions are accepted under Apache-2.0; by contributing you agree
your contribution is licensed under the same terms. (Historical: before
publication on 2026-12-28 the licence was pending and contributions were
by invitation.)

Rules that never bend:

1. The host agent is the scientist. No autonomous pipeline, hidden director,
   or mandatory workflow may be introduced.
2. No fake engines, placeholder tools reported as functional, invented
   references, fabricated tests or benchmarks, or hidden failures.
3. Core stays stdlib-only and zero-mandatory-cost. New dependencies need a
   `TECHNOLOGY_REGISTRY.json` entry with verified licence, justification,
   and an optional/adapter boundary.
4. Every requirement maps to implementation files, acceptance criteria, and
   tests in `REQUIREMENTS_TRACEABILITY.json`. Update it in the same change.
5. Numerical code reports assumptions, tolerances, convergence, and error;
   approximations are never presented as exact results.
6. External content is untrusted data. Network, spend, and destructive
   actions require explicit authorization.
7. Document limitations in `KNOWN_LIMITATIONS.md` in the same change that
   introduces them.

## Development setup

```bash
git clone https://github.com/YuhanLabsAI/Sia.git
cd Sia
python3 -m pip install -e .          # core: stdlib only
python3 -m pip install -e ".[all]"   # optional: numpy, scipy, sympy
PYTHONPATH=src python3 -m unittest discover -s tests
sia capabilities                     # expect 50 engines, 202 tools (0.2.0)
```

Requires Python >= 3.10. No paid service, API key, GPU, or network access
is needed to build or test the core; tests that would need the network
are skipped or mocked, never silently passed.

## Pull requests

- Keep changes scoped; state what changed, why, and how it was verified
  (exact test command and result).
- New or changed tools must be registered in the catalog with input/output
  schemas, limitations, and tests; regenerate
  `schemas/tool-registry.json` from the live registry when the inventory
  changes, and update counts wherever they are stated.
- Numerical claims need a reference value, tolerance, and seed where
  randomness is involved. Report failures as failures.
- Update `CHANGELOG.md` under "Unreleased" and the traceability/backlog
  files in the same change.
- Do not commit credentials, private data, generated build artifacts
  (`dist/`, `build/`, `__pycache__/`), or third-party code without a
  licence audit entry.

## Reporting issues

Use the templates in `.github/ISSUE_TEMPLATE/`. Include the Sia version
(`sia capabilities`), Python version, operating system, exact command or
tool id and parameters, expected vs actual result, and a minimal
reproduction. Security vulnerabilities go through `SECURITY.md`, never a
public issue.
