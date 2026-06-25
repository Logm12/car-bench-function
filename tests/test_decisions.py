import unittest

import src.tools.implementations
from src.agent.decisions import (
    DecisionChoice,
    DecisionService,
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
            payload = {"choice": choice.value, "selected_tools": []}
            if choice == DecisionChoice.CALL_TOOLS:
                payload["selected_tools"] = ["climate_control"]
            fake = FakeStructuredLlm([payload])
            service = DecisionService(llm_factory=lambda model: fake)
            decision = service.decide("USER: test")
            self.assertEqual(decision.choice, choice)
            self.assertTrue(decision.reason)

    def test_decision_selects_multiple_registered_tools(self):
        fake = FakeStructuredLlm([
            {
                "choice": "CALL_TOOLS",
                "selected_tools": ["climate_control", "media_control"],
            }
        ])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Lower temperature and play music")
        self.assertEqual(result.choice, DecisionChoice.CALL_TOOLS)
        self.assertEqual(result.selected_tools, ["climate_control", "media_control"])
        self.assertTrue(result.reason)

    def test_decision_rejects_hallucinated_tool_and_asks_for_clarification(self):
        fake = FakeStructuredLlm([
            {"choice": "CALL_TOOLS", "selected_tools": ["fly_the_car"]},
            {"choice": "CALL_TOOLS", "selected_tools": ["fly_the_car"]},
        ])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Make the car fly")
        self.assertEqual(result.choice, DecisionChoice.ASK_FOLLOW_UP)
        self.assertEqual(result.selected_tools, [])

    def test_decision_falls_back_to_json_when_structured_output_returns_none(self):
        service = DecisionService(
            llm_factory=lambda model: FakeJsonFallbackLlm(
                '{"choice":"CALL_TOOLS","selected_tools":["climate_control"]}'
            )
        )
        result = service.decide("USER: Bat dieu hoa")
        self.assertEqual(result.choice, DecisionChoice.CALL_TOOLS)
        self.assertEqual(result.selected_tools, ["climate_control"])

    def test_gate_failure_falls_back_to_follow_up(self):
        fake = FakeStructuredLlm([])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("unclear")
        self.assertEqual(result.choice, DecisionChoice.ASK_FOLLOW_UP)

    def test_simple_greeting_answers_directly_without_model_retry(self):
        fake = FakeStructuredLlm([])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Xin chao")
        self.assertEqual(result.choice, DecisionChoice.ANSWER_DIRECTLY)
        self.assertTrue(result.reason)

    def test_time_of_day_greeting_answers_directly_without_model_retry(self):
        fake = FakeStructuredLlm([])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Chao buoi sang")
        self.assertEqual(result.choice, DecisionChoice.ANSWER_DIRECTLY)

    def test_greeting_with_action_still_uses_decision_model(self):
        fake = FakeStructuredLlm([
            {"choice": DecisionChoice.CALL_TOOLS.value, "selected_tools": ["climate_control"]}
        ])
        service = DecisionService(llm_factory=lambda model: fake)
        result = service.decide("USER: Chao buoi sang, bat dieu hoa 22 do")
        self.assertEqual(result.choice, DecisionChoice.CALL_TOOLS)

    def test_decision_prompt_includes_required_tool_parameters(self):
        fake = FakeStructuredLlm([{"choice": DecisionChoice.ASK_FOLLOW_UP.value, "selected_tools": []}])
        service = DecisionService(llm_factory=lambda model: fake)
        service.decide("USER: Dan duong den Da Lat")
        user_prompt = fake.messages[-1].content
        self.assertIn("navigation_route_planner", user_prompt)
        self.assertIn("dest_lat (type=number; required; Destination latitude.)", user_prompt)
        self.assertIn("routing_mode (enum=['fast', 'short', 'eco']; default='fast'; Preferred route type.)", user_prompt)

    def test_decision_prompt_includes_tool_argument_schema(self):
        fake = FakeStructuredLlm([{"choice": "CALL_TOOLS", "selected_tools": ["climate_control"]}])
        service = DecisionService(llm_factory=lambda model: fake)
        service.decide("USER: Bat dieu hoa 22 do")
        user_prompt = fake.messages[-1].content
        self.assertIn("climate_control", user_prompt)
        self.assertIn("device (enum=['ac', 'temp', 'fan", user_prompt)
        self.assertIn("value (type=string", user_prompt)


if __name__ == "__main__":
    unittest.main()
