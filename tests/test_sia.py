"""Sia core tests. Run: PYTHONPATH=src python -m unittest discover -s tests -v
(or pip install -e . then python -m unittest discover -s tests)"""
import json
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import SiaLab, dispatch, OPERATIONS  # noqa: E402
from sia.errors import SiaError, NetworkDisabled, ValidationError  # noqa: E402
from sia.mcp import handle_message  # noqa: E402
from sia.sandbox import run_sandboxed  # noqa: E402
from sia.workspace import Workspace  # noqa: E402


class SiaTestCase(unittest.TestCase):
    def setUp(self):
        self.lab = SiaLab()

    def run_tool(self, tool_id, params=None):
        return self.lab.invoke(tool_id, params or {})["result"]


class TestRegistry(SiaTestCase):
    def test_forty_plus_engines_each_with_tools(self):
        caps = self.lab.capabilities()
        self.assertGreaterEqual(caps["engines"], 40)
        self.assertGreaterEqual(caps["tools"], 60)
        for engine in self.lab.registry.list_engines():
            self.assertTrue(engine["tools"], engine["id"])

    def test_every_tool_fully_described(self):
        for t in self.lab.registry.list_tools():
            for key in ("id", "version", "engine", "purpose", "input_schema",
                        "output_schema", "permissions", "resources",
                        "limitations", "validation", "provenance",
                        "failure_conditions"):
                self.assertIn(key, t, f"{t['id']} missing {key}")
            self.assertFalse(t["resources"]["paid_service"])

    def test_unknown_tool_and_bad_params_structured(self):
        with self.assertRaises(SiaError):
            self.lab.invoke("sia.nope", {})
        with self.assertRaises(ValidationError):
            self.lab.invoke("sia.numeric.integrate", {"expression": "x"})
        with self.assertRaises(ValidationError):
            self.lab.invoke("sia.stats.describe", {"data": "not-a-list"})

    def test_plugin_registration_and_permission_enforcement(self):
        self.lab.register_plugin_tool(
            "plugin.double", "plugin_engine", "double a number",
            lambda p, ctx: {"value": p["x"] * 2},
            input_schema={"type": "object", "required": ["x"],
                          "properties": {"x": {"type": "number"}}})
        self.assertEqual(self.run_tool("plugin.double", {"x": 21})["value"], 42)
        self.lab.register_plugin_tool(
            "plugin.secret", "plugin_engine", "needs permission",
            lambda p, ctx: {"ok": True}, permissions=("admin",))
        with self.assertRaises(SiaError):
            self.lab.invoke("plugin.secret", {})


class TestMath(SiaTestCase):
    def test_integrate_known_answers(self):
        r = self.run_tool("sia.numeric.integrate",
                          {"expression": "sin(x)", "a": 0, "b": math.pi, "n": 2000})
        self.assertAlmostEqual(r["value"], 2.0, places=9)
        self.assertFalse(r["exact"])
        r = self.run_tool("sia.numeric.integrate",
                          {"expression": "x**2", "a": 0, "b": 1, "n": 1000})
        self.assertAlmostEqual(r["value"], 1 / 3, places=9)

    def test_derivative_root_linear_interpolate(self):
        r = self.run_tool("sia.numeric.derivative",
                          {"expression": "x**3", "x": 2})
        self.assertAlmostEqual(r["value"], 12.0, places=4)
        r = self.run_tool("sia.numeric.root_find",
                          {"expression": "x**2-2", "a": 0, "b": 2})
        self.assertTrue(r["converged"])
        self.assertAlmostEqual(r["root"], math.sqrt(2), places=10)
        with self.assertRaises(SiaError):  # no sign change reported, not hidden
            self.lab.invoke("sia.numeric.root_find",
                            {"expression": "x**2+1", "a": -1, "b": 1})
        r = self.run_tool("sia.numeric.linear_solve",
                          {"A": [[2, 1], [1, 3]], "b": [5, 10]})
        self.assertAlmostEqual(r["x"][0], 1.0, places=9)
        self.assertAlmostEqual(r["x"][1], 3.0, places=9)
        self.assertLess(r["residual_inf_norm"], 1e-9)
        r = self.run_tool("sia.numeric.interpolate",
                          {"xs": [0, 1, 2], "ys": [0, 1, 4], "x": 1.5})
        self.assertAlmostEqual(r["value"], 2.25, places=9)

    def test_symbolic_and_dimensions(self):
        try:
            r = self.run_tool("sia.symbolic.compute",
                              {"operation": "diff", "expression": "x**3"})
            self.assertEqual(r["result"], "3*x**2")
            self.assertTrue(r["exact"])
            r = self.run_tool("sia.symbolic.compute",
                              {"operation": "solve", "expression": "x**2-4"})
            self.assertEqual(sorted(r["solutions"]), ["-2", "2"])
        except SiaError as e:  # sympy absent: explicit, acceptable
            self.assertEqual(e.code, "dependency_missing")
        r = self.run_tool("sia.symbolic.dimensional_check",
                          {"terms": {"a": {"L": 1}, "b": {"L": 1, "T": -1}}})
        self.assertFalse(r["consistent"])

    def test_optimization(self):
        r = self.run_tool("sia.optimize.nelder_mead",
                          {"expression": "(x-1)**2+(y+2)**2",
                           "variables": ["x", "y"], "x0": [0, 0]})
        self.assertAlmostEqual(r["x"]["x"], 1.0, places=3)
        self.assertAlmostEqual(r["x"]["y"], -2.0, places=3)
        r = self.run_tool("sia.optimize.grid_search",
                          {"expression": "x**2", "variables": ["x"],
                           "bounds": {"x": [-2, 2]}, "points_per_dim": 41})
        self.assertAlmostEqual(r["value"], 0.0, places=9)
        r = self.run_tool("sia.optimize.evolutionary",
                          {"expression": "x**2+y**2", "variables": ["x", "y"],
                           "bounds": {"x": [-3, 3], "y": [-3, 3]},
                           "population": 30, "generations": 60, "seed": 7})
        self.assertLess(r["value"], 0.05)
        r = self.run_tool("sia.design_space.pareto",
                          {"points": [[1, 2], [2, 1], [2, 2]]})
        self.assertEqual(len(r["pareto_front"]), 2)

    def test_statistics(self):
        r = self.run_tool("sia.stats.describe", {"data": [1, 2, 3, 4, 5]})
        self.assertEqual(r["mean"], 3.0)
        self.assertLess(r["mean_ci95"][0], 3.0)
        r = self.run_tool("sia.stats.t_test",
                          {"a": [1, 2, 3, 4], "b": [5, 6, 7, 8]})
        self.assertLess(r["t_statistic"], 0)
        if r["p_value_two_sided"] is not None:
            self.assertLess(r["p_value_two_sided"], 0.01)
        r = self.run_tool("sia.stats.regression",
                          {"xs": [0, 1, 2, 3], "ys": [1, 3, 5, 7]})
        self.assertAlmostEqual(r["slope"], 2.0, places=9)
        self.assertAlmostEqual(r["r_squared"], 1.0, places=9)
        r = self.run_tool("sia.stats.bayesian_beta",
                          {"successes": 8, "trials": 10})
        self.assertAlmostEqual(r["posterior_mean"], 9 / 12, places=9)

    def test_logic_and_formal(self):
        r = self.run_tool("sia.logic.truth_table",
                          {"expression": "a or not a"})
        self.assertTrue(r["tautology"])
        r = self.run_tool("sia.logic.sat", {"expression": "a and not b"})
        self.assertTrue(r["satisfiable"])
        self.assertTrue(r["models"][0]["a"])
        r = self.run_tool("sia.formal.proof_check",
                          {"premises": ["a", "not a or b"], "conclusion": "b"})
        self.assertTrue(r["valid"])
        r = self.run_tool("sia.formal.proof_check",
                          {"premises": ["a or b"], "conclusion": "a"})
        self.assertFalse(r["valid"])
        self.assertIsNotNone(r["counterexample"])

    def test_uncertainty_and_causal(self):
        r = self.run_tool("sia.uncertainty.monte_carlo",
                          {"expression": "x+y",
                           "inputs": {"x": {"dist": "normal", "mean": 10, "std": 1},
                                      "y": {"dist": "normal", "mean": 5, "std": 1}},
                           "samples": 5000, "seed": 1})
        self.assertAlmostEqual(r["mean"], 15.0, delta=0.15)
        r = self.run_tool("sia.causal.difference_in_means",
                          {"treated": [10, 11, 9, 10], "control": [5, 6, 4, 5]})
        self.assertAlmostEqual(r["estimate_difference_in_means"], 5.0)
        self.assertIn("identification_warning", r)


class TestResearch(SiaTestCase):
    def test_network_tools_refuse_without_permission(self):
        for tool in ("sia.discovery.search_openalex",
                     "sia.discovery.search_crossref",
                     "sia.discovery.search_arxiv"):
            with self.assertRaises(SiaError) as cm:
                self.lab.invoke(tool, {"query": "test"})
            self.assertIn(cm.exception.code,
                          ("permission_denied", "network_disabled"))

    def test_literature_tools(self):
        r = self.run_tool("sia.literature.dedup", {"sources": [
            {"id": "1", "doi": "10.1/a", "title": "Paper One"},
            {"id": "2", "doi": "10.1/a", "title": "Paper One copy"},
            {"id": "3", "title": "Other"}]})
        self.assertEqual(r["kept_count"], 2)
        r = self.run_tool("sia.literature.prisma",
                          {"identified": 100, "duplicates_removed": 10,
                           "excluded_title_abstract": 60,
                           "excluded_full_text": 20})
        self.assertEqual(r["included"], 10)
        r = self.run_tool("sia.citation.traverse",
                          {"edges": [{"from": "a", "to": "b"},
                                     {"from": "b", "to": "c"}],
                           "start": "a"})
        self.assertEqual(r["count"], 3)
        r = self.run_tool("sia.citation.metrics",
                          {"papers": [{"citations": c} for c in (10, 8, 5, 4, 3)]})
        self.assertEqual(r["h_index"], 4)
        r = self.run_tool("sia.fact.verify_doi", {"doi": "not-a-doi"})
        self.assertFalse(r["format_valid"])
        r = self.run_tool("sia.fact.verify_doi", {"doi": "10.1000/xyz123"})
        self.assertTrue(r["format_valid"])

    def test_search_gap_synthesis(self):
        docs = [{"id": "1", "text": "quantum sensors measure magnetic fields precisely"},
                {"id": "2", "text": "cooking recipes for pasta and sauce"}]
        r = self.run_tool("sia.search.tfidf",
                          {"documents": docs, "query": "quantum sensors"})
        self.assertEqual(r["ranked"][0]["id"], "1")
        r = self.run_tool("sia.gap.cooccurrence", {"documents": [
            {"id": "1", "keywords": ["a", "b"]},
            {"id": "2", "keywords": ["a", "b"]},
            {"id": "3", "keywords": ["c", "d"]},
            {"id": "4", "keywords": ["c", "d"]}]})
        self.assertTrue(any(set(p["pair"]) == {"a", "c"}
                            for p in r["absent_pairs"]))
        r = self.run_tool("sia.synthesis.extractive", {"documents": [
            {"id": "1", "text": "Cats sleep a lot every day. Dogs bark at night often."},
            {"id": "2", "text": "Cats sleep in warm sunny places daily."}]})
        self.assertTrue(r["extracts"])
        self.assertIn("source_id", r["extracts"][0])

    def test_knowledge_evidence_hypothesis(self):
        self.run_tool("sia.knowledge.add_node",
                      {"id": "n1", "kind": "concept", "label": "Heat"})
        self.run_tool("sia.knowledge.add_node",
                      {"id": "n2", "kind": "concept", "label": "Expansion"})
        self.run_tool("sia.knowledge.add_edge",
                      {"from": "n1", "to": "n2", "relation": "causes"})
        r = self.run_tool("sia.knowledge.query",
                          {"path_from": "n1", "path_to": "n2"})
        self.assertEqual(r["path"], ["n1", "n2"])
        self.run_tool("sia.fact.add_claim",
                      {"id": "c1", "text": "Heat expands metals",
                       "classification": "reported_finding"})
        self.run_tool("sia.evidence.add",
                      {"id": "e1", "claim_id": "c1", "stance": "supports",
                       "description": "lab measurement", "source_id": "s1"})
        self.run_tool("sia.evidence.add",
                      {"id": "e2", "claim_id": "c1", "stance": "contradicts",
                       "description": "anomalous alloy", "source_id": "s2"})
        r = self.run_tool("sia.evidence.claim_report", {"claim_id": "c1"})
        self.assertEqual((r["supporting"], r["contradicting"]), (1, 1))
        r = self.run_tool("sia.contradiction.scan", {"claims": [
            "the treatment improves recovery time significantly",
            "the treatment does not improve recovery time"]})
        self.assertEqual(len(r["claims_with_conflicting_evidence"]), 1)
        r = self.run_tool("sia.hypothesis.register",
                          {"id": "h1", "statement": "X increases Y",
                           "predictions": ["Y rises with X"],
                           "falsification_criteria": ["Y flat as X rises"]})
        self.assertTrue(r["testable"])
        r = self.run_tool("sia.first_principles.decompose",
                          {"question": "why?", "components": [
                              {"name": "a", "known": ["k"], "assumed": ["s"],
                               "unknown": ["u"]}]})
        self.assertEqual(r["total_assumptions"], 1)
        r = self.run_tool("sia.cross_domain.map",
                          {"domain_a": [{"concept": "feedback",
                                         "keywords": ["loop", "control"]}],
                           "domain_b": [{"concept": "thermostat",
                                         "keywords": ["loop", "temperature"]}]})
        self.assertTrue(r["mappings"])


class TestExperiments(SiaTestCase):
    def test_design_sweep_sensitivity(self):
        r = self.run_tool("sia.experiment.factorial",
                          {"factors": {"a": [1, 2], "b": ["x", "y", "z"]}})
        self.assertEqual(r["run_count"], 6)
        r = self.run_tool("sia.experiment.latin_hypercube",
                          {"bounds": {"x": [0, 1], "y": [0, 10]},
                           "samples": 20, "seed": 3})
        self.assertEqual(r["count"], 20)
        r = self.run_tool("sia.experiment.sweep",
                          {"expression": "x**2", "variables": ["x"],
                           "grid": {"x": [-2, -1, 0, 1, 2]}})
        self.assertEqual(r["best"]["x"], 0)
        r = self.run_tool("sia.sensitivity.one_at_a_time",
                          {"expression": "2*x+y", "variables": ["x", "y"],
                           "base": {"x": 1, "y": 1}})
        self.assertEqual(r["effects_ranked"][0]["variable"], "x")
        r = self.run_tool("sia.sensitivity.ablation",
                          {"full_score": 0.9, "ablated": {"a": 0.7, "b": 0.85}})
        self.assertEqual(r["most_important"], "a")
        r = self.run_tool("sia.experiment.monte_carlo_pi",
                          {"samples": 20000, "seed": 5})
        self.assertAlmostEqual(r["estimate"], math.pi, delta=0.05)

    def test_simulation(self):
        r = self.run_tool("sia.simulation.ode_rk4",
                          {"expression": "y", "y0": 1, "x_end": 1, "steps": 1000})
        self.assertAlmostEqual(r["y_final"], math.e, places=6)
        r = self.run_tool("sia.simulation.queue",
                          {"arrival_rate": 2, "service_rate": 3,
                           "customers": 20000, "seed": 2})
        self.assertAlmostEqual(r["mean_sojourn"], 1.0, delta=0.15)
        r = self.run_tool("sia.simulation.sir",
                          {"beta": 0.05, "gamma": 0.1, "population": 200,
                           "steps": 100, "seed": 2})
        self.assertEqual(sum(r["final"][k] for k in "SIR"), 200)

    def test_sir_standard_mass_action_final_size(self):
        # Regression (Phase III phys-02): beta/gamma are textbook rates
        # with incidence beta*S*I/N and R0=beta/gamma.  The old
        # unnormalised per-contact beta infected ~everyone even at
        # R0=0.5.  Final-size equation z = 1 - exp(-R0*z); R0=3 gives
        # z ~= 0.9405 (attack rate for negligible initial infected).
        lo, hi = 0.0, 1.0
        for _ in range(200):
            mid = (lo + hi) / 2
            if mid < 1 - math.exp(-3 * mid):
                lo = mid
            else:
                hi = mid
        z = (lo + hi) / 2
        self.assertAlmostEqual(z, 0.9405, delta=0.001)
        r = self.run_tool("sia.simulation.sir",
                          {"beta": 0.3, "gamma": 0.1,
                           "population": 100000, "steps": 300, "seed": 42,
                           "initial_infected": 10})
        self.assertAlmostEqual(r["R0"], 3.0)
        self.assertEqual(r["final"]["I"], 0)  # epidemic finished
        self.assertEqual(sum(r["final"][k] for k in "SIR"), 100000)
        self.assertAlmostEqual(r["ever_infected_fraction"], z, delta=0.01)
        # Subcritical R0=0.5 must die out, not infect ~everyone.
        r = self.run_tool("sia.simulation.sir",
                          {"beta": 0.05, "gamma": 0.1,
                           "population": 100000, "steps": 300, "seed": 7,
                           "initial_infected": 10})
        self.assertAlmostEqual(r["R0"], 0.5)
        self.assertEqual(r["final"]["I"], 0)
        self.assertLess(r["ever_infected_fraction"], 0.01)
        # Rates, not probabilities: beta/gamma may exceed 1 and the
        # same R0 gives the same final size on a rescaled clock.
        r = self.run_tool("sia.simulation.sir",
                          {"beta": 3.0, "gamma": 1.0,
                           "population": 100000, "steps": 100, "seed": 42,
                           "initial_infected": 10})
        self.assertAlmostEqual(r["R0"], 3.0)
        self.assertEqual(r["final"]["I"], 0)
        self.assertAlmostEqual(r["ever_infected_fraction"], z, delta=0.01)
        with self.assertRaises(ValidationError):
            self.lab.invoke("sia.simulation.sir",
                            {"beta": -0.3, "gamma": 0.1})
        with self.assertRaises(ValidationError):
            self.lab.invoke("sia.simulation.sir",
                            {"beta": 0.3, "gamma": 0.1, "population": 10,
                             "initial_infected": 11})

    def test_data_code_benchmark_viz(self):
        csv_text = "a,b\n1,x\n2,y\n2,y\n,missing\n"
        r = self.run_tool("sia.data.csv_profile", {"csv_text": csv_text})
        self.assertEqual(r["row_count"], 4)
        r = self.run_tool("sia.data.csv_clean", {"csv_text": csv_text})
        self.assertEqual(r["duplicates_dropped"], 1)
        r = self.run_tool("sia.code.analyze",
                          {"code": "import math\ndef f(x):\n    if x:\n        return 1\n    return 0\n"})
        self.assertEqual(r["functions"][0]["name"], "f")
        self.assertGreaterEqual(r["max_complexity"], 2)
        r = self.run_tool("sia.code.evaluate",
                          {"expression": "x*2+1", "variables": {"x": 3}})
        self.assertEqual(r["value"], 7)
        with self.assertRaises(SiaError):  # no arbitrary code via expressions
            self.lab.invoke("sia.code.evaluate",
                            {"expression": "__import__('os')", "variables": {}})
        r = self.run_tool("sia.algorithm.complexity_fit",
                          {"sizes": [10, 100, 1000],
                           "times": [0.01, 1.0, 100.0]})
        self.assertAlmostEqual(r["estimated_exponent"], 2.0, places=6)
        r = self.run_tool("sia.benchmark.run",
                          {"expression": "n*n", "sizes": [100, 1000],
                           "repeats": 3})
        self.assertEqual(len(r["results"]), 2)
        self.assertGreater(r["results"][0]["median_s"], 0)
        r = self.run_tool("sia.visualization.svg_chart",
                          {"xs": [0, 1, 2], "ys": [0, 1, 4], "title": "t"})
        self.assertIn("<svg", r["svg"])

    def test_reproducibility_hardware_innovation(self):
        r = self.run_tool("sia.reproducibility.manifest",
                          {"experiment_id": "exp1", "seed": 42})
        self.assertIn("manifest_sha256", r["manifest"])
        r = self.run_tool("sia.reproducibility.environment")
        self.assertIn("python", r)
        r = self.run_tool("sia.hardware.discover")
        self.assertIn("gpu_detected", r)
        self.assertIn("cpu_count", r)
        r = self.run_tool("sia.hardware.resource_budget", {"memory_mb": 512})
        self.assertFalse(r["paid_services_required"])
        r = self.run_tool("sia.innovation.score",
                          {"criteria": {"novelty": {"score": 0.8, "weight": 2},
                                        "feasibility": {"score": 0.5, "weight": 1}}})
        self.assertAlmostEqual(r["weighted_score"], 0.7, places=9)
        r = self.run_tool("sia.technology.compare",
                          {"technologies": [
                              {"name": "A", "criteria": {"speed": 9}},
                              {"name": "B", "criteria": {"speed": 5}}],
                           "weights": {"speed": 1}})
        self.assertEqual(r["ranking"][0]["name"], "A")
        r = self.run_tool("sia.algorithm_discovery.symbolic_regression",
                          {"xs": [0, 1, 2, 3, 4], "ys": [0, 1, 4, 9, 16],
                           "population": 200, "generations": 60, "seed": 11})
        self.assertIn("expression", r)
        self.assertLess(r["mse"], 5.0)

    def test_validation_publication(self):
        r = self.run_tool("sia.peer_review.checklist",
                          {"checks": {"question_clear": True,
                                      "methods_reproducible": True}})
        self.assertEqual(r["passed"], 2)
        self.assertTrue(r["unassessed"])
        r = self.run_tool("sia.integrity.check",
                          {"references": [{"title": "Ghost"}],
                           "claims": [{"text": "unsupported"}]})
        self.assertFalse(r["clean"])
        r = self.run_tool("sia.writing.structure_check",
                          {"sections": {"abstract": "one two three"}})
        self.assertIn("methods", r["missing"])
        r = self.run_tool("sia.documentation.generate")
        self.assertIn("sia.numeric.integrate", r["markdown"])
        r = self.run_tool("sia.artifact.hash", {"content": "hello"})
        self.assertEqual(len(r["sha256"]), 64)


class TestSandboxWorkspaceGraph(SiaTestCase):
    def test_sandbox_success_error_timeout_network(self):
        r = run_sandboxed("RESULT = 6 * 7")
        self.assertTrue(r["ok"]); self.assertEqual(r["result"], 42)
        r = run_sandboxed("raise ValueError('boom')")
        self.assertFalse(r["ok"]); self.assertIn("boom", r["error"])
        r = run_sandboxed("import socket; socket.create_connection(('127.0.0.1', 9))")
        self.assertFalse(r["ok"])
        r = run_sandboxed("while True: pass", timeout_s=2)
        self.assertTrue(r["timed_out"])
        r = self.run_tool("sia.experiment.sandbox_execute",
                          {"code": "print('hi')\nRESULT = [1,2,3]"})
        self.assertEqual(r["result"], [1, 2, 3])
        self.assertIn("hi", r["stdout"])

    def test_workspace_lifecycle_export_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "ws")
            self.lab.create_workspace(path, "test", "objective")
            r = self.run_tool("sia.artifact.add",
                              {"name": "data.txt", "content": "hello sia"})
            self.assertEqual(r["artifact"]["bytes"], 9)
            r = self.run_tool("sia.artifact.verify")
            self.assertTrue(r["all_ok"])
            exported = self.lab.workspace.export_zip(
                os.path.join(tmp, "ws.zip"))
            self.assertTrue(os.path.exists(exported["path"]))
            ws2 = Workspace.import_zip(exported["path"],
                                       os.path.join(tmp, "ws2"))
            self.assertTrue(ws2.verify_artifacts()["all_ok"])
            self.assertIn("@graph", ws2.ro_crate())
            self.assertIn("activity", ws2.prov_json())
            # tamper detection
            with open(os.path.join(tmp, "ws2", "artifacts", "data.txt"), "w") as fh:
                fh.write("tampered")
            self.assertFalse(ws2.verify_artifacts()["all_ok"])

    def test_graph_parallel_condition_checkpoint_resume(self):
        graph = self.lab.create_graph("g", nodes=[
            {"id": "a", "tool": "sia.code.evaluate",
             "params": {"expression": "2+3", "variables": {}}},
            {"id": "b", "tool": "sia.stats.describe",
             "params": {"data": [1, 2, 3]}},
            {"id": "c", "tool": "sia.code.evaluate",
             "params": {"expression": "x*10",
                        "variables": {"x": {"$from": "a",
                                            "path": "result.value"}}},
             "depends_on": ["a"],
             "condition": {"node": "a", "path": "result.value",
                           "op": ">", "value": 0}},
            {"id": "d", "tool": "sia.code.evaluate",
             "params": {"expression": "1", "variables": {}},
             "depends_on": ["a"],
             "condition": {"node": "a", "path": "result.value",
                           "op": "<", "value": 0}},
        ])
        report = graph.execute(self.lab)
        self.assertEqual(report["status"], "completed")
        self.assertEqual(report["results"]["c"]["result"]["value"], 50)
        self.assertTrue(report["results"]["d"]["skipped"])
        with tempfile.TemporaryDirectory() as tmp:
            ckpt = os.path.join(tmp, "ckpt.json")
            graph.checkpoint(ckpt)
            resp = dispatch(self.lab, "sia.execution.resume",
                            {"checkpoint_path": ckpt})
            self.assertTrue(resp["ok"])
        # cycle detection
        bad = self.lab.create_graph("bad", nodes=[
            {"id": "x", "tool": "sia.code.evaluate",
             "params": {"expression": "1"}, "depends_on": ["y"]},
            {"id": "y", "tool": "sia.code.evaluate",
             "params": {"expression": "1"}, "depends_on": ["x"]}])
        with self.assertRaises(SiaError):
            bad.execute(self.lab)


class TestProtocolInterfaces(SiaTestCase):
    def test_all_29_srp_operations(self):
        self.assertEqual(len(OPERATIONS), 29)
        for op in ("sia.capabilities.list", "sia.engines.list",
                   "sia.tools.list", "sia.skills.list", "sia.prompts.list",
                   "sia.resources.inspect", "sia.validation.run",
                   "sia.evidence.query"):
            resp = dispatch(self.lab, op, {})
            self.assertTrue(resp["ok"], f"{op}: {resp}")
        resp = dispatch(self.lab, "sia.engines.describe",
                        {"engine_id": "statistics"})
        self.assertTrue(resp["ok"])
        resp = dispatch(self.lab, "sia.tools.describe",
                        {"tool_id": "sia.stats.describe"})
        self.assertTrue(resp["ok"])
        resp = dispatch(self.lab, "sia.tools.invoke",
                        {"tool_id": "sia.code.evaluate",
                         "params": {"expression": "1+1"}})
        self.assertEqual(resp["result"]["result"]["value"], 2)
        resp = dispatch(self.lab, "unknown.operation", {})
        self.assertFalse(resp["ok"])
        resp = dispatch(self.lab, "sia.capabilities.list", {},
                        protocol_version="9.0")
        self.assertFalse(resp["ok"])
        self.assertEqual(resp["error"]["code"], "version_mismatch")
        resp = dispatch(self.lab, "sia.plugins.register", {})
        self.assertFalse(resp["ok"])  # no remote code registration

    def test_graph_via_srp(self):
        resp = dispatch(self.lab, "sia.graph.create", {"name": "g", "nodes": [
            {"id": "a", "tool": "sia.code.evaluate",
             "params": {"expression": "3*3"}}]})
        gid = resp["result"]["graph_id"]
        resp = dispatch(self.lab, "sia.graph.execute", {"graph_id": gid})
        self.assertEqual(resp["result"]["status"], "completed")
        resp = dispatch(self.lab, "sia.execution.status", {"graph_id": gid})
        self.assertTrue(resp["ok"])
        resp = dispatch(self.lab, "sia.execution.cancel", {"graph_id": gid})
        self.assertTrue(resp["ok"])

    def test_mcp(self):
        resp = handle_message(self.lab, {"jsonrpc": "2.0", "id": 1,
                                         "method": "initialize",
                                         "params": {}})
        self.assertEqual(resp["result"]["serverInfo"]["name"],
                         "sia-research-lab")
        resp = handle_message(self.lab, {"jsonrpc": "2.0", "id": 2,
                                         "method": "tools/list"})
        self.assertGreaterEqual(len(resp["result"]["tools"]), 60)
        resp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 3, "method": "tools/call",
            "params": {"name": "sia.code.evaluate",
                       "arguments": {"expression": "2**10"}}})
        self.assertFalse(resp["result"]["isError"])
        payload = json.loads(resp["result"]["content"][0]["text"])
        self.assertEqual(payload["result"]["value"], 1024)
        resp = handle_message(self.lab, {
            "jsonrpc": "2.0", "id": 4, "method": "tools/call",
            "params": {"name": "sia.discovery.search_openalex",
                       "arguments": {"query": "x"}}})
        self.assertTrue(resp["result"]["isError"])  # network not enabled

    def test_rest_api(self):
        import threading
        import urllib.request
        from http.server import ThreadingHTTPServer
        from sia.api import make_handler
        server = ThreadingHTTPServer(("127.0.0.1", 0), make_handler(self.lab))
        port = server.server_address[1]
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            with urllib.request.urlopen(
                    f"http://127.0.0.1:{port}/capabilities", timeout=5) as r:
                data = json.loads(r.read())
            self.assertTrue(data["ok"])
            req = urllib.request.Request(
                f"http://127.0.0.1:{port}/invoke",
                data=json.dumps({"tool_id": "sia.code.evaluate",
                                 "params": {"expression": "5+5"}}).encode(),
                headers={"Content-Type": "application/json"})
            with urllib.request.urlopen(req, timeout=5) as r:
                data = json.loads(r.read())
            self.assertEqual(data["result"]["result"]["value"], 10)
        finally:
            server.shutdown()

    def test_validate_self_check(self):
        report = self.lab.validate()
        self.assertTrue(report["all_passed"], report)


if __name__ == "__main__":
    unittest.main()
