#!/usr/bin/env python3
"""Sia example — the host agent is the scientist; Sia provides instruments.
Run from the repo root:  PYTHONPATH=src python3 examples/knowledge_graph_evidence.py
(or after `pip install -e .`, from anywhere)."""
import os, sys
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))
from sia import SiaLab

lab = SiaLab()

"""Knowledge graph with claim-evidence links and a contradiction check."""
lab.invoke("sia.fact.add_claim", {"id": "claim:1",
    "text": "Method M improves accuracy on dataset D", "classification": "reported_finding"})
lab.invoke("sia.knowledge.add_node", {"id": "claim:1", "kind": "claim",
    "label": "Method M improves accuracy on dataset D"})
lab.invoke("sia.knowledge.add_node", {"id": "src:1", "kind": "source",
    "label": "Primary study, Table 2"})
lab.invoke("sia.knowledge.add_edge", {"from": "src:1", "to": "claim:1",
    "relation": "supports"})
lab.invoke("sia.evidence.add", {"id": "ev:1", "claim_id": "claim:1",
    "stance": "supports", "description": "Table 2 reports +3.1 points",
    "source_id": "src:1", "locator": "Table 2"})
print("path:", lab.invoke("sia.knowledge.query",
      {"path_from": "src:1", "path_to": "claim:1"})["result"])
report = lab.invoke("sia.evidence.claim_report", {"claim_id": "claim:1"})["result"]
print("supporting:", report["supporting"], "contradicting:", report["contradicting"])
print("contradictions:", lab.invoke("sia.contradiction.scan", {})["result"])
