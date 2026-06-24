import unittest

from src.agent.evaluation import decision_metrics, tool_selection_metrics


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
            [["vehicle_control", "multimedia_control"], ["weather_assistant"]],
            [["vehicle_control", "multimedia_control"], ["web_search"]],
        )
        self.assertAlmostEqual(metrics["precision"], 2 / 3)
        self.assertAlmostEqual(metrics["recall"], 2 / 3)
        self.assertEqual(metrics["exact_match"], 0.5)


if __name__ == "__main__":
    unittest.main()
