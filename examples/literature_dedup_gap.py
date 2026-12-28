#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/literature_dedup_gap.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""Literature deduplication + research-gap sketch on a small local corpus."""
records = [
    {"id": "a1", "title": "Symbolic regression for scientific discovery", "doi": "10.0000/example.1", "keywords": ["symbolic regression", "discovery"]},
    {"id": "a2", "title": "Symbolic Regression for Scientific Discovery", "doi": "10.0000/example.1", "keywords": ["symbolic regression"]},
    {"id": "b1", "title": "Bayesian uncertainty in simulation", "doi": "10.0000/example.2", "keywords": ["bayesian", "simulation", "uncertainty"]},
    {"id": "c1", "title": "Uncertainty-aware symbolic models", "doi": "10.0000/example.3", "keywords": ["symbolic regression", "uncertainty"]},
]
dedup = lab.invoke("sia.literature.dedup", {"sources": records})["result"]
print("kept:", dedup["kept_count"], "duplicates:", len(dedup["duplicates"]))
gap = lab.invoke("sia.gap.cooccurrence", {"documents": records, "min_keyword_docs": 1})["result"]
print("absent keyword pairs (candidate gaps; verify before claiming a gap):", gap["absent_pairs"])
