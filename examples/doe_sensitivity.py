#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/doe_sensitivity.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""Factorial DOE + one-at-a-time sensitivity."""
design = lab.invoke("sia.experiment.factorial", {
    "factors": {"temperature": [20, 30, 40], "dose": [0, 5, 10]}})["result"]
print("design runs:", design["run_count"])
sens = lab.invoke("sia.sensitivity.one_at_a_time", {
    "expression": "r*K*(1-2/K)", "variables": ["r", "K"],
    "base": {"r": 0.4, "K": 100.0}, "relative_delta": 0.1})["result"]
print("base value:", sens["base_value"])
for row in sens["effects_ranked"]:
    print(" sensitivity", row["variable"], row["normalized_sensitivity"])
print("note:", sens["note"])
