# Getting Started

```bash
git clone https://github.com/YuhanLabsAI/Sia.git
cd Sia
python3 -m pip install -e .          # stdlib-only core
python3 -m pip install -e ".[all]"   # optional numpy/scipy/sympy
sia --help
sia capabilities   # 1.0.0: 50 engines, 210 tools, 29 SRP operations, protocol_version 1.0
sia engines
sia hardware
```

Discover engines/tools/skills/prompts before invoking anything. Create a
workspace, record objectives and assumptions, and keep every claim linked
to evidence with an epistemic label. Interfaces (SDK/CLI/MCP/REST) share
SRP semantics — see `../PROTOCOL_SPECIFICATION.md` and
`../AGENT_INTEGRATION.md`. Read `../KNOWN_LIMITATIONS.md` first:
Apache-2.0, public repository, not on PyPI, no GPU validation, skills
not behaviourally evaluated, OpenAlex live success unproven (persistent
HTTP 429 in live validation; pass a polite-pool `mailto`). Upgrading
from 0.1.0 is backward compatible — see README.
