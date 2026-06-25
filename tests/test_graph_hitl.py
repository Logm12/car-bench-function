import unittest
from unittest.mock import patch
from uuid import uuid4

from langchain_core.messages import AIMessage, ToolMessage
from langgraph.types import Command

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


class SosDecision:
    def decide(self, conversation, memory_context="", disabled_tools=None):
        return When2CallDecision(choice=DecisionChoice.CALL_TOOLS)

    def select_tools(self, conversation, disabled_tools=None):
        return ToolSelectionDecision(
            status=SelectionStatus.SELECTED,
            selected_tools=["emergency_sos_trigger"],
        )


class SosLlm:
    def invoke(self, messages):
        if any(isinstance(message, ToolMessage) for message in messages):
            return AIMessage(content="Da xu ly yeu cau SOS.")
        return AIMessage(
            content="",
            tool_calls=[
                {
                    "name": "emergency_sos_trigger",
                    "args": {"severity": "low"},
                    "id": "sos-call",
                    "type": "tool_call",
                }
            ],
        )


class TestGraphHitl(unittest.TestCase):
    def test_risky_tool_interrupts_and_resumes(self):
        thread_id = str(uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        initial = {
            "messages": [("user", "Gui SOS")],
            "driver_id": "driver-test",
            "thread_id": thread_id,
            "retry_count": 0,
        }
        with (
            patch("src.agent.nodes.guardrail_service", SafeGuard()),
            patch("src.agent.nodes.memory_service", NoMemory()),
            patch("src.agent.nodes.decision_service", SosDecision()),
            patch("src.agent.nodes.get_llm", return_value=SosLlm()),
        ):
            interrupted = agent_app.invoke(initial, config=config)
            self.assertIn("__interrupt__", interrupted)
            self.assertFalse(any(isinstance(item, ToolMessage) for item in interrupted["messages"]))

            completed = agent_app.invoke(Command(resume={"approved": True}), config=config)
            self.assertEqual(completed["response_status"], "completed")
            self.assertTrue(any(isinstance(item, ToolMessage) for item in completed["messages"]))

    def test_rejected_confirmation_never_executes_tool(self):
        thread_id = str(uuid4())
        config = {"configurable": {"thread_id": thread_id}}
        with (
            patch("src.agent.nodes.guardrail_service", SafeGuard()),
            patch("src.agent.nodes.memory_service", NoMemory()),
            patch("src.agent.nodes.decision_service", SosDecision()),
            patch("src.agent.nodes.get_llm", return_value=SosLlm()),
            patch("src.agent.nodes.executor.execute_many") as execute_many,
        ):
            interrupted = agent_app.invoke(
                {
                    "messages": [("user", "Gui SOS")],
                    "driver_id": "driver-test",
                    "thread_id": thread_id,
                    "retry_count": 0,
                },
                config=config,
            )
            self.assertIn("__interrupt__", interrupted)

            completed = agent_app.invoke(Command(resume={"approved": False}), config=config)
            execute_many.assert_not_called()
            self.assertTrue(
                any(
                    isinstance(item, ToolMessage) and "CANCELLED" in str(item.content)
                    for item in completed["messages"]
                )
            )


if __name__ == "__main__":
    unittest.main()
