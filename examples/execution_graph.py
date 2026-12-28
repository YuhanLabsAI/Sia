#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/execution_graph.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""Agent-controlled execution graph: parallel branches, then a dependent join.
sia.graph.create / sia.graph.execute are SRP protocol operations, not invoke
tools; the Python SDK equivalents are lab.create_graph(...) and
graph.execute(lab). (Power/sample-size analysis is available separately
as sia.stats.power_analysis; this example's second branch runs a t-test.)"""
from sia.lab import dispatch
created = dispatch(lab, "sia.graph.create", {"name": "example", "nodes": [
    {"id": "integrate", "tool": "sia.numeric.integrate",
     "params": {"expression": "x**2", "a": 0, "b": 1}},
    {"id": "ttest", "tool": "sia.stats.t_test",
     "params": {"a": [2.1, 2.4, 1.9, 2.8], "b": [3.0, 3.4, 2.9, 3.8]}},
    {"id": "manifest", "tool": "sia.reproducibility.manifest",
     "params": {"experiment_id": "graph-example", "seed": 7},
     "depends_on": ["integrate", "ttest"]},
]})
assert created["ok"], created
graph_id = created["result"]["graph_id"]
done = dispatch(lab, "sia.graph.execute", {"graph_id": graph_id})
assert done["ok"], done
report = done["result"]
print("status:", report["status"], "completed:", sorted(report["completed"]))
print("integral:", report["results"]["integrate"]["result"]["value"])
print("t-test p:", report["results"]["ttest"]["result"]["p_value_two_sided"])
