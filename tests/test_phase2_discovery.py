"""Phase II Track C tests: task/evaluator/sealed/discovery/ablation/
evidence/post-hoc/campaign/inspector instruments."""
import copy
import math
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from sia import phase2_discovery as P  # noqa: E402
from sia.errors import ValidationError  # noqa: E402
from sia.registry import Registry, ToolSpec  # noqa: E402
from sia.workspace import Workspace  # noqa: E402

S = {"type": "string"}; N = {"type": "number"}; I = {"type": "integer"}
B = {"type": "boolean"}; A = {"type": "array"}; O = {"type": "object"}
TYPES = {"S": S, "I": I, "N": N, "B": B, "A": A, "O": O}


def make_registry(reg=None):
    reg = reg or Registry()

    def T(tid, engine, purpose, handler, props, required=(),
          perms=("compute",), limitations=(), basis="", network=False):
        reg.add_tool(ToolSpec(
            id=tid, engine=engine, purpose=purpose,
            input_schema={"type": "object", "properties": props,
                          "required": list(required)},
            output_schema=O, handler=handler, permissions=list(perms),
            limitations=list(limitations), scientific_basis=basis))

    P.register(reg, T, TYPES)
    return reg


def valid_task():
    return {
        "id": "task-1", "objective": "Beat the baseline",
        "question": "Does X improve accuracy?",
        "hypotheses": ["X improves accuracy"],
        "constraints": ["CPU only"],
        "datasets": [{"id": "ds-1"}],
        "protocol": "Train on dev, evaluate sealed on final",
        "editable_artifacts": ["model.py"],
        "protected_artifacts": ["evaluator.py", "final_split.json"],
        "metrics": [{"name": "accuracy", "direction": "higher"}],
        "rubric": [{"criterion": "accuracy", "weight": 0.6, "max_score": 10},
                   {"criterion": "clarity", "weight": 0.4, "max_score": 5}],
        "baselines": ["majority-class"],
        "compute_budget": {"cpu_hours": 4, "cost": 0},
        "reproducibility": {"seeds": [1, 2, 3], "environment": "python3.12"},
        "acceptance_criteria": ["accuracy > baseline with CI excluding 0"],
        "ethics": "Public dataset; no personal data",
    }


class TrackCTestCase(unittest.TestCase):
    def setUp(self):
        self.reg = make_registry()

    def run_tool(self, tool_id, params=None, ctx=None):
        return self.reg.invoke(tool_id, params or {}, ctx=ctx)["result"]


class TestRegistration(TrackCTestCase):
    def test_tools_and_new_engines(self):
        self.assertEqual(len(self.reg.tools), 43)
        for engine in ("research_task", "evaluator", "sealed_evaluation",
                       "ablation", "campaign", "inspector"):
            self.assertIn(engine, self.reg.engines)
            self.assertTrue([t for t in self.reg.tools.values()
                             if t.engine == engine])

    def test_catalog_registry_includes_track_c_without_collisions(self):
        # catalog.py auto-registers phase2_discovery via register(reg, T, types)
        from sia.catalog import build_registry
        reg = build_registry()
        self.assertIn("sia.sealed.final_evaluate", reg.tools)
        self.assertIn("sia.evidence.add", reg.tools)  # pre-existing kept
        track_c = [t for t in reg.tools if t.startswith(
            ("sia.task.", "sia.evaluator.", "sia.sealed.", "sia.ablation.",
             "sia.campaign.", "sia.inspector.", "sia.posthoc."))]
        self.assertGreaterEqual(len(track_c), 31)


class TestTaskContract(TrackCTestCase):
    def test_validate_and_register(self):
        out = self.run_tool("sia.task.validate", {"task": valid_task()})
        self.assertTrue(out["valid"], out)
        rec = self.run_tool("sia.task.register",
                            {"task": valid_task()})["task_record"]
        self.assertEqual(rec["task_hash"], out["task_hash"])
        changed = valid_task(); changed["objective"] = "different"
        self.assertNotEqual(
            self.run_tool("sia.task.validate", {"task": changed})["task_hash"],
            out["task_hash"])

    def test_editable_protected_overlap_invalid(self):
        task = valid_task()
        task["editable_artifacts"] = ["evaluator.py"]
        out = self.run_tool("sia.task.validate", {"task": task})
        self.assertFalse(out["valid"])
        with self.assertRaises(ValidationError):
            self.run_tool("sia.task.register", {"task": task})

    def test_rubric_weighted_score_and_evidence_required(self):
        rubric = valid_task()["rubric"]
        out = self.run_tool("sia.task.rubric_score", {
            "rubric": rubric,
            "scores": {"accuracy": {"score": 8, "evidence": ["run-1"]},
                       "clarity": {"score": 5, "evidence": ["report.md"]}}})
        # 0.6*(8/10) + 0.4*(5/5) = 0.88
        self.assertAlmostEqual(out["total_fraction"], 0.88)
        self.assertAlmostEqual(out["total_percent"], 88.0)
        with self.assertRaises(ValidationError):
            self.run_tool("sia.task.rubric_score", {
                "rubric": rubric,
                "scores": {"accuracy": {"score": 8, "evidence": []},
                           "clarity": {"score": 5, "evidence": ["r"]}}})


class TestEvaluator(TrackCTestCase):
    EV = {"id": "acc", "metric": "accuracy",
          "metric_params": {"allowed_labels": [0, 1]}}

    def test_register_hash_immutable(self):
        ev = self.run_tool("sia.evaluator.register",
                           {"evaluator": self.EV})["evaluator"]
        self.assertEqual(len(ev["content_hash"]), 64)
        tampered = dict(ev); tampered["metric"] = "f1"
        with self.assertRaises(ValidationError):
            self.run_tool("sia.evaluator.evaluate", {
                "evaluator": tampered, "predictions": [0, 1],
                "targets": [0, 1]})

    def test_validate_determinism_and_adversarial(self):
        out = self.run_tool("sia.evaluator.validate", {
            "evaluator": self.EV,
            "sample": {"predictions": [0, 1, 1], "targets": [0, 1, 0]},
            "adversarial_cases": [
                {"name": "bad label", "predictions": [2, 0],
                 "targets": [0, 0], "expect": "reject"},
                {"name": "length mismatch", "predictions": [0],
                 "targets": [0, 1], "expect": "reject"},
                {"name": "constant guesser", "predictions": [0, 0, 0, 0],
                 "targets": [0, 1, 0, 1], "expect": "score_at_most",
                 "threshold": 0.5},
            ]})
        self.assertTrue(out["valid"], out)
        self.assertTrue(out["checks"][0]["passed"])
        self.assertAlmostEqual(out["checks"][0]["score_first"], 2 / 3)

    def test_baseline_compare_paired_bootstrap(self):
        out = self.run_tool("sia.evaluator.baseline_compare", {
            "evaluator": {"metric": "mae"},
            "predictions": [1.0, 2.0, 3.0, 4.0],
            "baseline_predictions": [2.0, 3.0, 4.0, 5.0],
            "targets": [1.0, 2.0, 3.0, 4.0], "n_boot": 200})
        self.assertEqual(out["candidate_score"], 0.0)
        self.assertEqual(out["baseline_score"], 1.0)
        self.assertTrue(out["candidate_better"])
        self.assertTrue(out["paired_bootstrap"]["ci_excludes_zero"])


class TestSealed(TrackCTestCase):
    def seal(self):
        return self.run_tool("sia.sealed.seal", {
            "evaluator": {"id": "acc", "metric": "accuracy"},
            "dataset": {"id": "ds", "targets": [0, 1, 1, 0]},
            "split": {"dev_ids": [1, 2], "final_ids": [3, 4]}})["manifest"]

    def test_final_evaluation_happy_path(self):
        manifest = self.seal()
        out = self.run_tool("sia.sealed.final_evaluate", {
            "manifest": manifest, "evaluator": {"id": "acc", "metric": "accuracy"},
            "dataset": {"id": "ds", "targets": [0, 1, 1, 0]},
            "predictions": [0, 1, 0, 0],
            "baseline_predictions": [0, 0, 0, 0], "n_boot": 200})
        self.assertEqual(out["score"], 0.75)
        self.assertTrue(out["access_audit"]["holdout_clean"])

    def test_tamper_detection_actually_fails(self):
        manifest = self.seal()
        tampered_ds = {"id": "ds", "targets": [0, 1, 1, 1]}  # one label flipped
        check = self.run_tool("sia.sealed.verify", {
            "manifest": manifest, "evaluator": {"id": "acc", "metric": "accuracy"},
            "dataset": tampered_ds})
        self.assertFalse(check["intact"])
        with self.assertRaises(ValidationError):
            self.run_tool("sia.sealed.final_evaluate", {
                "manifest": manifest,
                "evaluator": {"id": "acc", "metric": "accuracy"},
                "dataset": tampered_ds, "predictions": [0, 1, 1, 1]})
        # Tampering with the manifest itself is also detected.
        forged = copy.deepcopy(manifest)
        forged["dataset_hash"] = "0" * 64
        check2 = self.run_tool("sia.sealed.verify", {
            "manifest": forged, "evaluator": {"id": "acc", "metric": "accuracy"},
            "dataset": {"id": "ds", "targets": [0, 1, 1, 0]}})
        self.assertFalse(check2["intact"])

    def test_dev_phase_holdout_access_refused(self):
        manifest = self.seal()
        state = self.run_tool("sia.sealed.split_register", {
            "name": "main", "dev_ids": [1, 2], "final_ids": [3, 4]})["state"]
        state = self.run_tool("sia.sealed.access_record", {
            "state": state, "split": "final", "phase": "dev",
            "purpose": "peek"})["state"]
        with self.assertRaises(ValidationError):
            self.run_tool("sia.sealed.final_evaluate", {
                "manifest": manifest,
                "evaluator": {"id": "acc", "metric": "accuracy"},
                "dataset": {"id": "ds", "targets": [0, 1, 1, 0]},
                "predictions": [0, 1, 1, 0], "state": state})

    def test_split_overlap_rejected_and_uncertainty(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.sealed.split_register", {
                "name": "x", "dev_ids": [1], "final_ids": [1]})
        out = self.run_tool("sia.sealed.uncertainty", {
            "evaluator": {"metric": "accuracy"},
            "predictions": [0, 1, 1, 0, 1, 0],
            "targets": [0, 1, 0, 0, 1, 1], "n_boot": 200,
            "prediction_runs": [[0, 1, 1, 0, 1, 0], [0, 1, 0, 0, 1, 1]]})
        self.assertLessEqual(out["bootstrap_ci"]["ci_low"], out["score"])
        self.assertIn("repeated_runs", out)


class TestDiscovery(TrackCTestCase):
    def test_candidate_lineage_and_backtrack(self):
        state = {}
        for cand in ({"id": "root", "score": 0.5},
                     {"id": "a", "parent_id": "root", "score": 0.9},
                     {"id": "b", "parent_id": "root", "score": 0.7},
                     {"id": "a1", "parent_id": "a", "score": 0.6}):
            out = self.run_tool("sia.discovery.candidate_register",
                                {"state": state, "candidate": cand})
            state = out["state"]
        self.assertEqual(out["lineage"], ["root", "a", "a1"])
        tree = self.run_tool("sia.discovery.candidate_tree",
                             {"state": state, "current_id": "a1"})
        self.assertEqual(tree["best_candidate"], "a")
        self.assertEqual(tree["backtrack_candidates"][0]["id"], "b")
        with self.assertRaises(ValidationError):
            self.run_tool("sia.discovery.candidate_register",
                          {"state": state,
                           "candidate": {"id": "x", "parent_id": "ghost"}})

    def test_ucb_ranking_known_case(self):
        out = self.run_tool("sia.discovery.ucb_rank", {"candidates": [
            {"id": "exploited", "mean_reward": 0.9, "visits": 10},
            {"id": "rare", "mean_reward": 0.5, "visits": 1},
            {"id": "new", "visits": 0}]})
        ranked = [r["id"] for r in out["ranked"]]
        self.assertEqual(ranked, ["new", "rare", "exploited"])
        rare = out["ranked"][1]
        self.assertAlmostEqual(
            rare["ucb"], 0.5 + math.sqrt(2) * math.sqrt(math.log(11)))
        self.assertEqual(out["recommended_next"], "new")

    def test_convergence_history_negative_memory_novelty(self):
        conv = self.run_tool("sia.discovery.convergence",
                             {"series": [0.1, 0.5, 0.8, 0.9, 0.9001, 0.9002],
                              "window": 3, "tolerance": 0.01})
        self.assertTrue(conv["plateau"])
        hist = self.run_tool("sia.discovery.search_history",
                             {"event": {"action": "try", "score": 0.5}})
        hist = self.run_tool("sia.discovery.search_history",
                             {"state": hist["state"],
                              "event": {"action": "try", "score": 0.7}})
        self.assertEqual(hist["best_score"], 0.7)
        self.assertEqual(hist["improvements"], 1)
        neg = self.run_tool("sia.discovery.negative_results", {
            "record": {"id": "n1", "finding": "X does not help",
                       "reason": "null_effect"}})
        self.assertEqual(neg["by_reason"], {"null_effect": 1})
        mem = self.run_tool("sia.discovery.research_memory", {
            "note": {"text": "learning rate 0.01 diverged",
                     "provenance": "run-7", "tags": ["lr"]},
            "query": "learning rate"})
        self.assertEqual(mem["matches"][0]["id"], "note-1")
        with self.assertRaises(ValidationError):  # provenance required
            self.run_tool("sia.discovery.research_memory",
                          {"note": {"text": "orphan note"}})
        nov = self.run_tool("sia.discovery.novelty_check", {
            "candidate_text": "graph neural network for molecules",
            "prior_work": [
                {"id": "p1", "text": "graph neural network for molecules"},
                {"id": "p2", "text": "medieval poetry analysis"}]})
        self.assertEqual(nov["closest_prior_id"], "p1")
        self.assertAlmostEqual(nov["max_similarity"], 1.0, places=6)
        self.assertIn("NOT semantic proof", nov["note"])


class TestAblation(TrackCTestCase):
    def test_plan_modes(self):
        plan = self.run_tool("sia.ablation.plan",
                             {"mode": "removal",
                              "components": ["attention", "dropout"]})
        self.assertEqual([r["run_id"] for r in plan["runs"]],
                         ["full", "without-attention", "without-dropout"])
        fact = self.run_tool("sia.ablation.plan",
                             {"mode": "factorial",
                              "factors": {"A": [0, 1], "B": [0, 1]}})
        self.assertEqual(fact["run_count"], 4)

    def test_analyze_effects(self):
        out = self.run_tool("sia.ablation.analyze", {
            "full": {"scores": [0.90, 0.92, 0.91]},
            "variants": [{"name": "no-attention",
                          "scores": [0.70, 0.72, 0.71]},
                         {"name": "no-dropout", "score": 0.905}]})
        self.assertEqual(out["largest_drop"], "no-attention")
        self.assertAlmostEqual(out["variants"][0]["effect_vs_full"], -0.20)
        self.assertIsNotNone(out["variants"][0]["cohens_d"])
        self.assertIsNone(out["variants"][1]["effect_ci_low"])

    def test_factorial_interaction_known_values(self):
        # cells: A0B0=10 A1B0=14 A0B1=12 A1B1=20
        # main A = 17-11 = 6 ; main B = 16-12 = 4 ; DiD = (20-14)-(12-10) = 4
        results = [{"config": {"A": a, "B": b}, "score": s}
                   for (a, b), s in [((0, 0), 10), ((1, 0), 14),
                                     ((0, 1), 12), ((1, 1), 20)]]
        out = self.run_tool("sia.ablation.factorial_analyze",
                            {"results": results})
        self.assertAlmostEqual(out["main_effects"]["A"], 6.0)
        self.assertAlmostEqual(out["main_effects"]["B"], 4.0)
        inter = out["interactions"]["AxB"]
        self.assertAlmostEqual(inter["difference_of_differences"], 4.0)
        self.assertAlmostEqual(inter["coded_regression_coefficient"], 1.0)

    def test_replication_and_generalization_gap(self):
        rep = self.run_tool("sia.ablation.replication", {
            "groups": {"model": [0.80, 0.82, 0.81, 0.83]},
            "reference_value": 0.75, "threshold": 0.80})
        row = rep["groups"][0]
        self.assertAlmostEqual(row["mean"], 0.815)
        self.assertEqual(row["fraction_at_or_above_threshold"], 1.0)
        self.assertLess(row["vs_reference"]["p_value_two_sided"], 0.05)
        gap = self.run_tool("sia.ablation.generalization_gap", {
            "dev": {"scores": [0.95, 0.94]}, "holdout": {"scores": [0.80, 0.81]},
            "tolerance": 0.05})
        self.assertAlmostEqual(gap["generalization_gap"], 0.14)
        self.assertTrue(gap["overfit_flag"])


class TestEvidence(TrackCTestCase):
    def test_graph_audit(self):
        out = self.run_tool("sia.evidence.graph_audit", {
            "claims": [{"id": "c1"}, {"id": "c2"}, {"id": "c3", "retracted": True}],
            "evidence": [
                {"id": "e1", "claim_id": "c1", "stance": "supports"},
                {"id": "e2", "claim_id": "c1", "stance": "contradicts"},
                {"id": "e3", "claim_id": "c3", "stance": "supports"},
                {"id": "e4", "claim_id": "ghost", "stance": "supports"}]})
        self.assertEqual(out["unsupported_claims"], ["c2"])
        self.assertEqual(out["claims_with_contradictory_evidence"][0]["claim_id"],
                         "c1")
        self.assertEqual(out["retracted_claims_still_supported"], ["c3"])
        self.assertEqual(out["orphan_evidence"], ["e4"])
        self.assertFalse(out["healthy"])

    def test_quality_citation_and_versions(self):
        q = self.run_tool("sia.evidence.quality_score", {"evidence": [
            {"id": "weak", "design": "anecdote"},
            {"id": "strong", "design": "rct", "sample_size": 1000,
             "preregistered": True, "peer_reviewed": True}]})
        self.assertEqual(q["evidence"][0]["id"], "strong")
        cit = self.run_tool("sia.evidence.citation_validate", {"citations": [
            {"id": "ok", "doi": "10.1038/s41586-020-2649-2", "year": 2020},
            {"id": "bad", "doi": "10.123/xyz", "year": 3000}]})
        self.assertTrue(cit["citations"][0]["format_ok"])
        self.assertFalse(cit["citations"][1]["format_ok"])
        v1 = self.run_tool("sia.evidence.claim_version",
                           {"claim_id": "c", "text": "X improves Y"})
        v2 = self.run_tool("sia.evidence.claim_version", {
            "state": v1["state"], "claim_id": "c",
            "text": "X does not improve Y", "retracted": True})
        self.assertEqual(v2["version_count"], 2)
        self.assertTrue(v2["current"]["retracted"])
        self.assertTrue(v2["diff_vs_previous"]["changed"])


class TestPosthoc(TrackCTestCase):
    def test_error_outliers_subgroup_residuals_robustness(self):
        err = self.run_tool("sia.posthoc.error_analysis", {"records": [
            {"id": 1, "y_true": 10, "y_pred": 11, "group": "a"},
            {"id": 2, "y_true": 10, "y_pred": 20, "group": "b"},
            {"id": 3, "y_true": 10, "y_pred": 10, "group": "a"}]})
        self.assertEqual(err["analysis_label"], "exploratory")
        self.assertEqual(err["worst_records"][0]["id"], 2)
        out = self.run_tool("sia.posthoc.outliers",
                            {"values": [1, 1.1, 0.9, 1.05, 0.95, 1.0, 50]})
        self.assertEqual([o["value"] for o in out["outliers"]], [50])
        sub = self.run_tool("sia.posthoc.subgroup", {"records": [
            {"group": "a", "value": 1}, {"group": "a", "value": 3},
            {"group": "b", "value": 10}]})
        self.assertEqual(sub["subgroup_count"], 2)
        self.assertAlmostEqual(sub["bonferroni_alpha"], 0.025)
        res = self.run_tool("sia.posthoc.residuals",
                            {"y_true": [1, 2, 3, 4], "y_pred": [2, 3, 4, 5]})
        self.assertEqual(res["bias"], 1.0)
        rob = self.run_tool("sia.posthoc.robustness", {
            "conditions": [{"name": "clean", "scores": [0.9, 0.92]},
                           {"name": "noisy", "scores": [0.7, 0.72]}],
            "threshold": 0.8})
        self.assertEqual(rob["worst_condition"], "noisy")
        self.assertAlmostEqual(rob["max_degradation"], 0.20)
        self.assertEqual(rob["fraction_conditions_passing_threshold"], 0.5)

    def test_confirmatory_requires_preregistration(self):
        with self.assertRaises(ValidationError):
            self.run_tool("sia.posthoc.residuals", {
                "residuals": [0.1, -0.2, 0.3],
                "analysis_label": "confirmatory"})
        ok = self.run_tool("sia.posthoc.residuals", {
            "residuals": [0.1, -0.2, 0.3], "analysis_label": "confirmatory",
            "preregistration_id": "prereg-1"})
        self.assertEqual(ok["analysis_label"], "confirmatory")


class TestCampaign(TrackCTestCase):
    def manifest(self):
        return {"name": "sweep", "objective": "tune X",
                "experiments": [{"id": "e1", "tool": "sia.stats.describe"},
                                {"id": "e2", "depends_on": ["e1"]}],
                "budget": {"cpu_hours": 2, "cost": 10}}

    def test_manifest_progress_budget_checkpoint(self):
        out = self.run_tool("sia.campaign.manifest",
                            {"manifest": self.manifest()})
        state = out["state"]
        prog = self.run_tool("sia.campaign.progress", {"state": state})
        self.assertEqual(prog["ready_to_run"], ["e1"])
        state = self.run_tool("sia.campaign.experiment_record", {
            "state": state, "experiment_id": "e1", "status": "completed",
            "result": {"score": 0.9}, "duration_s": 60})["state"]
        prog = self.run_tool("sia.campaign.progress", {"state": state})
        self.assertEqual(prog["ready_to_run"], ["e2"])
        self.assertEqual(prog["completion_fraction"], 0.5)
        state = self.run_tool("sia.campaign.budget", {
            "state": state, "usage": {"cpu_hours": 1.9}})["state"]
        budget = self.run_tool("sia.campaign.budget", {"state": state})["budget"]
        self.assertEqual(budget["warnings_80pct"], ["cpu_hours"])
        self.assertTrue(budget["can_proceed"])
        with self.assertRaises(ValidationError):
            self.run_tool("sia.campaign.budget", {
                "state": state, "usage": {"cpu_hours": 1}, "enforce": True})
        ckpt = self.run_tool("sia.campaign.checkpoint", {"state": state})
        resumed = self.run_tool("sia.campaign.checkpoint", {
            "action": "resume", "checkpoint": ckpt["checkpoint"]})
        self.assertEqual(resumed["pending_experiments"], ["e2"])
        forged = copy.deepcopy(ckpt["checkpoint"])
        forged["state"]["experiments"]["e2"]["status"] = "completed"
        with self.assertRaises(ValidationError):
            self.run_tool("sia.campaign.checkpoint",
                          {"action": "resume", "checkpoint": forged})

    def test_cycle_rejected_and_failure_recovery(self):
        bad = self.manifest()
        bad["experiments"] = [{"id": "e1", "depends_on": ["e2"]},
                              {"id": "e2", "depends_on": ["e1"]}]
        check = self.run_tool("sia.campaign.manifest",
                              {"manifest": bad, "validate_only": True})
        self.assertFalse(check["valid"])
        state = self.run_tool("sia.campaign.manifest",
                              {"manifest": self.manifest()})["state"]
        out = self.run_tool("sia.campaign.failure_recovery", {
            "state": state, "experiment_id": "e1", "error": "OOM",
            "partial_result": {"epochs_done": 3}, "max_retries": 1})
        self.assertTrue(out["partial_result_preserved"])
        self.assertTrue(out["retryable"])
        self.assertEqual(out["experiment"]["status"], "planned")
        out2 = self.run_tool("sia.campaign.failure_recovery", {
            "state": out["state"], "experiment_id": "e1", "error": "OOM",
            "max_retries": 1})
        self.assertFalse(out2["retryable"])
        self.assertEqual(out2["experiment"]["partial_result"],
                         {"epochs_done": 3})


class TestInspector(TrackCTestCase):
    def test_inspect_and_html_with_workspace(self):
        with tempfile.TemporaryDirectory() as tmp:
            ws = Workspace.create(os.path.join(tmp, "ws"), objective="inspect me")
            ws.add_artifact("notes.txt", "hello")
            from sia.registry import Context
            ctx = Context(workspace=ws)
            out = self.run_tool("sia.inspector.inspect", {
                "access_log": [{"split": "final", "phase": "dev"}],
                "claims": [{"id": "c1"}], "evidence": []}, ctx=ctx)
            insp = out["inspection"]
            self.assertEqual(insp["workspace"]["artifact_count"], 1)
            self.assertFalse(insp["healthy"])
            self.assertTrue(any("final split" in w for w in insp["warnings"]))
            report = self.run_tool("sia.inspector.html_report", {
                "title": "Run <b>1</b>", "inspection": insp,
                "save_to_workspace": True}, ctx=ctx)
            self.assertIn("Run &lt;b&gt;1&lt;/b&gt;", report["html"])
            self.assertTrue(os.path.exists(report["path"]))
            self.assertEqual(len(report["sha256"]), 64)


if __name__ == "__main__":
    unittest.main()
