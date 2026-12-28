#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/ode_simulation.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""ODE simulation (logistic growth) with a convergence comparison.
There is no dedicated convergence tool yet: repeat the solver at several
resolutions and compare against the analytical solution."""
import math
exact = 100 / (1 + ((100 - 2) / 2) * math.exp(-0.4 * 30))
for steps in (150, 300, 600, 1200):
    sim = lab.invoke("sia.simulation.ode_rk4", {
        "expression": "0.4*y*(1-y/100)", "y0": 2.0, "x0": 0.0,
        "x_end": 30.0, "steps": steps})["result"]
    print(f"steps={steps:5d} y_final={sim['y_final']:.10f} abs_error={abs(sim['y_final']-exact):.3e}")
print("analytical y(30) =", exact)
