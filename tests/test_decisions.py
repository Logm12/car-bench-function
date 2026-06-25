import unittest

import src.tools.implementations
from src.agent.decisions import (
    DecisionChoice,
    DecisionService,
    SelectionStatus,
)


class FakeStructuredLlm:
    def __init__(self, responses):
        self.responses = list(responses)
        self.messages = None

    def with_structured_output(self, schema, method=None):
        self.schema = schema
        return self

    def invoke(self, messages):
        self.messages = messages
        if not self.responses:
            raise RuntimeError("no fake response")
        return self.responses.pop(0)


class FakeJsonFallbackLlm:
    def __init__(self, json_response):
        self.structured = FakeStructuredLlm([None])
        self.json_response = json_response

    def with_structured_output(self, schema, method=None):
        return self.structured

    def invoke(self, messages):
        from langchain_core.messages import AIMessage

        return AIMessage(content=self.json_response)


class TestDecisionService(unittest.TestCase):
    def test_when2call_four_choices(self):
        for choice in DecisionChoice:
            fake = FakeStructuredLlm([{"choice": choice.value}])
            service = DecisionService(llm_factory=lambda model: fake)
            decision = service.decide("USER: test")
            self.assertEqual(decision.choice, choice)
            self.assertTrue(decision.reason)

    def test_selector_supports_multiple_registered_tools(self):
        fake = FakeStructuredLlm([
            {
                "status": "SELECTED",
                "selected_tools": ["climate_control", "media_control"],
            }
        ])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.select_tools("Lower temperature and play music")
        self.assertEqual(result.status, SelectionStatus.SELECTED)
        self.assertEqual(result.selected_tools, ["climate_control", "media_control"])
        self.assertTrue(result.reason)

    def test_selector_rejects_hallucinated_tool_and_asks_for_clarification(self):
        fake = FakeStructuredLlm([
            {"status": "SELECTED", "selected_tools": ["fly_the_car"]},
            {"status": "SELECTED", "selected_tools": ["fly_the_car"]},
        ])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.select_tools("Make the car fly")
        self.assertEqual(result.status, SelectionStatus.AMBIGUOUS)
        self.assertEqual(result.selected_tools, [])

    def test_selector_falls_back_to_json_when_structured_output_returns_none(self):
        service = DecisionService(
            llm_factory=lambda model: FakeJsonFallbackLlm(
                '{"status":"SELECTED","selected_tools":["climate_control"]}'
            )
        )
        result = service.select_tools("Bat dieu hoa")
        self.assertEqual(result.status, SelectionStatus.SELECTED)
        self.assertEqual(result.selected_tools, ["climate_control"])

    def test_gate_failure_falls_back_to_follow_up(self):
        fake = FakeStructuredLlm([])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("unclear")
        self.assertEqual(result.choice, DecisionChoice.ASK_FOLLOW_UP)

    def test_simple_greeting_answers_directly_without_model_retry(self):
        fake = FakeStructuredLlm([])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Xin chào")
        self.assertEqual(result.choice, DecisionChoice.ANSWER_DIRECTLY)
        self.assertTrue(result.reason)

    def test_time_of_day_greeting_answers_directly_without_model_retry(self):
        fake = FakeStructuredLlm([])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Chào buổi sáng")
        self.assertEqual(result.choice, DecisionChoice.ANSWER_DIRECTLY)

    def test_greeting_with_action_still_uses_decision_model(self):
        fake = FakeStructuredLlm([{"choice": DecisionChoice.CALL_TOOLS.value}])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Chào buổi sáng, bật điều hòa 22 độ")
        self.assertEqual(result.choice, DecisionChoice.CALL_TOOLS)

    def test_decision_prompt_includes_required_tool_parameters(self):
        fake = FakeStructuredLlm([{"choice": DecisionChoice.ASK_FOLLOW_UP.value}])
        service = DecisionService(llm_factory=lambda model: fake)
        service.decide("USER: Dan duong den Da Lat")
        user_prompt = fake.messages[-1].content
        self.assertIn("navigation_route_planner", user_prompt)
        self.assertIn("Required parameters: dest_lat, dest_lng.", user_prompt)


if __name__ == "__main__":
    unittest.main()
