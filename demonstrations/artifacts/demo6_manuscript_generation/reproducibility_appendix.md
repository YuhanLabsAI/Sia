{
  "appendix_markdown": "## Reproducibility Appendix\n\n- Python: 3.12.3 (main, Aug 31 2026, 10:18:26) [GCC 13.3.0]\n- Platform: Linux-7.0.0-58-generic-x86_64-with-glibc2.39 (x86_64)\n- CPU count: 4\n- Optional backends: {\"numpy\": \"1.26.4\", \"scipy\": \"1.11.4\", \"sympy\": \"1.12\", \"stdlib\": true}\n- Seeds: {\"did\": 20261228, \"iv\": 20261229, \"aipw\": 20261230, \"sobol\": 42, \"timeseries\": 7}\n- Parameters: {\"repeats\": 5}\n\nCommands:\n\n    python3 benchmarks/run_benchmarks.py --repeats 5\n    python3 demonstrations/demo6_manuscript_generation.py\n\n| Artifact | SHA-256 |\n| --- | --- |\n| ? | bd72456d5ed11a526c9bc2ac6ba76c8c6b2661b6b88dc1b4c6a42ac8dc9233a3 |\n\nAppendix record SHA-256: `54dee7c36e4cdb5dc928421ec186d77c975e94ad5339c6adff3a2f17838fbe08`\n",
  "record": {
    "environment": {
      "python": "3.12.3 (main, Aug 31 2026, 10:18:26) [GCC 13.3.0]",
      "platform": "Linux-7.0.0-58-generic-x86_64-with-glibc2.39",
      "machine": "x86_64",
      "cpu_count": 4,
      "backends": {
        "numpy": "1.26.4",
        "scipy": "1.11.4",
        "sympy": "1.12",
        "stdlib": true
      },
      "captured_at": 1798452412.4312804
    },
    "seeds": {
      "did": 20261228,
      "iv": 20261229,
      "aipw": 20261230,
      "sobol": 42,
      "timeseries": 7
    },
    "parameters": {
      "repeats": 5
    },
    "commands": [
      "python3 benchmarks/run_benchmarks.py --repeats 5",
      "python3 demonstrations/demo6_manuscript_generation.py"
    ],
    "artifacts": [
      {
        "name": "?",
        "sha256": "bd72456d5ed11a526c9bc2ac6ba76c8c6b2661b6b88dc1b4c6a42ac8dc9233a3",
        "hash_source": "supplied by caller (not recomputed)"
      }
    ],
    "data_sources": [
      "synthetic fixtures defined in benchmarks/run_benchmarks.py"
    ],
    "generated_at_unix": 1798452412.4312875,
    "record_sha256": "54dee7c36e4cdb5dc928421ec186d77c975e94ad5339c6adff3a2f17838fbe08"
  },
  "missing_hashes": []
}