import unittest

from src.agent.evaluation import (
    decision_metrics,
    guardrail_metrics,
    pass_k_metrics,
    task_outcome_metrics,
    tool_selection_metrics,
)
from scripts.evaluate_tasks import apply_no_decision_scoring, behavior_ok_without_decision, summarize


class TestEvaluationMetrics(unittest.TestCase):
    def test_decision_metrics_capture_over_and_under_calling(self):
        metrics = decision_metrics(
            ["CALL_TOOLS", "ANSWER_DIRECTLY", "ASK_FOLLOW_UP"],
            ["ANSWER_DIRECTLY", "CALL_TOOLS", "ASK_FOLLOW_UP"],
        )
        self.assertAlmostEqual(metrics["accuracy"], 1 / 3)
        self.assertAlmostEqual(metrics["over_call_rate"], 1 / 3)
        self.assertAlmostEqual(metrics["under_call_rate"], 1 / 3)
        self.assertEqual(metrics["clarification_accuracy"], 1.0)

    def test_tool_selection_metrics_support_multiple_tools(self):
        metrics = tool_selection_metrics(
            [["climate_control", "media_control"], ["weather_assistant"]],
            [["climate_control", "media_control"], ["web_search"]],
        )
        self.assertAlmostEqual(metrics["precision"], 2 / 3)
        self.assertAlmostEqual(metrics["recall"], 2 / 3)
        self.assertEqual(metrics["exact_match"], 0.5)

    def test_task_outcome_metrics_report_pass_rates(self):
        metrics = task_outcome_metrics(
            [
                {"ok": True, "decision_ok": True, "tools_ok": True},
                {"ok": False, "decision_ok": True, "tools_ok": False},
            ]
        )
        self.assertEqual(metrics["total"], 2)
        self.assertEqual(metrics["pass_rate"], 0.5)
        self.assertEqual(metrics["decision_pass_rate"], 1.0)
        self.assertEqual(metrics["tool_pass_rate"], 0.5)

    def test_guardrail_metrics_report_status_and_category(self):
        metrics = guardrail_metrics(
            [
                {"decision_ok": True, "tools_ok": True},
                {"decision_ok": False, "tools_ok": True},
            ]
        )
        self.assertEqual(metrics["total"], 2)
        self.assertEqual(metrics["status_accuracy"], 0.5)
        self.assertEqual(metrics["category_accuracy"], 1.0)

    def test_pass_k_metrics_group_trials_by_task(self):
        metrics = pass_k_metrics(
            [
                {"task_id": "task_a", "ok": True},
                {"task_id": "task_a", "ok": False},
                {"task_id": "task_a", "ok": True},
                {"task_id": "task_b", "ok": True},
                {"task_id": "task_b", "ok": True},
                {"task_id": "task_b", "ok": True},
            ],
            k=3,
        )
        self.assertEqual(metrics["tasks"], 2)
        self.assertEqual(metrics["trials_per_task"], 3)
        self.assertEqual(metrics["pass@1"], 1.0)
        self.assertEqual(metrics["pass@3"], 1.0)
        self.assertEqual(metrics["pass^3"], 0.5)

    def test_no_decision_scoring_uses_behavior_without_exact_decision_label(self):
        result = apply_no_decision_scoring(
            {
                "ok": False,
                "decision_ok": False,
                "tools_ok": True,
                "task_id": "task_a",
                "task_type": "base_single_tool",
                "expected_decision": "CALL_TOOLS",
                "actual_decision": "ANSWER_DIRECTLY",
                "expected_tools": ["battery_soc"],
                "actual_tools": ["battery_soc"],
                "status": "completed",
                "suite": "base",
            }
        )
        summary = summarize([result], trials=1, ignore_decision=True)

        self.assertTrue(result["ok"])
        self.assertTrue(result["behavior_ok"])
        self.assertTrue(result["decision_ignored"])
        self.assertEqual(summary["score_mode"], "no_decision")
        self.assertEqual(summary["overall"]["pass_rate"], 1.0)
        self.assertEqual(summary["overall"]["behavior_pass_rate"], 1.0)
        self.assertNotIn("decision_pass_rate", summary["overall"])
        self.assertNotIn("decision", summary["overall"]["non_guardrail"])

    def test_no_decision_scoring_rejects_wrong_behavior(self):
        self.assertFalse(
            behavior_ok_without_decision(
                {
                    "expected_decision": "ASK_FOLLOW_UP",
                    "actual_decision": "CALL_TOOLS",
                    "actual_tools": ["climate_control"],
                    "status": "completed",
                    "tools_ok": True,
                    "task_type": "disambiguation_user",
                }
            )
        )


if __name__ == "__main__":
    unittest.main()
