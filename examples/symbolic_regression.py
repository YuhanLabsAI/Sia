#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/symbolic_regression.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""Symbolic regression on y = x^2 + 2x + 1 samples; classify novelty honestly."""
xs = [float(i) for i in range(9)]
ys = [x * x + 2 * x + 1 for x in xs]
fit = lab.invoke("sia.algorithm_discovery.symbolic_regression",
                 {"xs": xs, "ys": ys, "seed": 42})["result"]
print("expression:", fit["expression"], "mse:", fit["mse"], "r_squared:", fit["r_squared"])
print("Note: recovering (x+1)^2 is rediscovery of a known form, not novelty.")
