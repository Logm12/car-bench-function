import unittest
from unittest.mock import patch
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage

import src.tools.implementations
from src.agent.decisions import (
    DecisionChoice,
    SelectionStatus,
    ToolSelectionDecision,
    When2CallDecision,
)
from src.agent.graph import agent_app
from src.agent.guardrails import GuardrailResult


class SafeGuard:
    def assess_input(self, content):
        return GuardrailResult(safe=True)

    def assess_output(self, content):
        return GuardrailResult(safe=True)


class NoMemory:
    def search(self, query, driver_id):
        return ""

    def remember(self, user_text, assistant_text, driver_id):
        return False


class MultiTurnDecision:
    def __init__(self):
        self.calls = 0

    def decide(self, conversation, memory_context="", disabled_tools=None):
        self.calls += 1
        if self.calls == 1:
            return When2CallDecision(
                choice=DecisionChoice.ASK_FOLLOW_UP,
                missing_information=["station_id"],
                clarification_question="Anh/chị muốn kiểm tra trạm sạc nào?",
            )
        return When2CallDecision(choice=DecisionChoice.CALL_TOOLS)

    def select_tools(self, conversation, disabled_tools=None):
        return ToolSelectionDecision(
            status=SelectionStatus.SELECTED,
            selected_tools=["charging_reservation_system"],
        )


class ChargingLlm:
    def invoke(self, messages):
        if any(isinstance(message, ToolMessage) for message in messages):
            return AIMessage(content="Tram station-045 dang san sang.")
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "charging_reservation_system",
                    "args": {"action": "check_status", "station_id": "station-045"},
                    "id": "charging-status",
                    "type": "tool_call",
                }
            ],
        )


class TestMultiTurnFlow(unittest.TestCase):
    def test_clarification_resumes_pending_intent(self):
        thread_id = str(uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        decision = MultiTurnDecision()
        with (
            patch("src.agent.nodes.guardrail_service", SafeGuard()),
            patch("src.agent.nodes.memory_service", NoMemory()),
            patch("src.agent.nodes.decision_service", decision),
            patch("src.agent.nodes.get_llm", return_value=ChargingLlm()),
        ):
            first = agent_app.invoke(
                {
                    "messages": [("user", "Kiem tra tram sac")],
                    "driver_id": "driver-test",
                    "thread_id": thread_id,
                    "retry_count": 0,
                },
                config=config,
            )
            self.assertEqual(first["response_status"], "clarification_required")
            self.assertEqual(first["pending_intent"]["missing_information"], ["station_id"])

            second = agent_app.invoke(
                {
                    "messages": [("user", "station-045")],
                    "driver_id": "driver-test",
                    "thread_id": thread_id,
                    "response_status": "",
                },
                config=config,
            )
            self.assertEqual(second["response_status"], "completed")
            self.assertIsNone(second["pending_intent"])
            self.assertTrue(any(isinstance(item, ToolMessage) for item in second["messages"]))


if __name__ == "__main__":
    unittest.main()
