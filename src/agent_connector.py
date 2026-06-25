from dataclasses import dataclass, field
import logging
from typing import Any, Dict, Optional, List
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage
from langgraph.types import Command

import src.tools.implementations  # Trigger built-in tool registration.
from src.agent.graph import agent_app

logger = logging.getLogger("AgentConnector")


@dataclass
class AgentResponse:
    status: str
    message: str
    thread_id: str
    confirmation: Optional[Dict[str, Any]] = None
    state: Dict[str, Any] = field(default_factory=dict)


class AgentConnector:
    """Stable interface for invoking and resuming the stateful LangGraph agent."""

    def __init__(self, graph=agent_app):
        self.graph = graph

    def invoke(
        self,
        user_text: str,
        driver_id: str = "default-driver",
        thread_id: Optional[str] = None,
        disabled_tools: List[str] = None,
    ) -> AgentResponse:
        thread_id = thread_id or str(uuid4())
        state = {
            "messages": [HumanMessage(content=user_text)],
            "driver_id": driver_id,
            "thread_id": thread_id,
            "decision": "",
            "selected_tools": [],
            "missing_information": [],
            "clarification_question": None,
            "confirmation": None,
            "retry_count": 0,
            "last_error_code": None,
            "last_error_message": None,
            "response_status": "",
            "disabled_tools": disabled_tools or [],
        }
        try:
            result = self.graph.invoke(state, config=self._config(thread_id))
            return self._to_response(result, thread_id)
        except Exception as exc:
            logger.exception("Agent invocation failed | thread_id=%s", thread_id)
            return AgentResponse(status="failed", message=str(exc), thread_id=thread_id)

    def resume(self, approved: bool, thread_id: str) -> AgentResponse:
        try:
            result = self.graph.invoke(
                Command(resume={"approved": approved}),
                config=self._config(thread_id),
            )
            return self._to_response(result, thread_id)
        except Exception as exc:
            logger.exception("Agent resume failed | thread_id=%s", thread_id)
            return AgentResponse(status="failed", message=str(exc), thread_id=thread_id)

    @staticmethod
    def _config(thread_id: str) -> dict:
        return {"configurable": {"thread_id": thread_id}}

    @staticmethod
    def _to_response(result: Dict[str, Any], thread_id: str) -> AgentResponse:
        interrupts = result.get("__interrupt__", ())
        if interrupts:
            payload = interrupts[0].value
            return AgentResponse(
                status="confirmation_required",
                message=payload.get("message", "Cần xác nhận trước khi thực thi."),
                thread_id=thread_id,
                confirmation=payload,
                state=result,
            )

        message = "Đã xử lý yêu cầu."
        for item in reversed(result.get("messages", [])):
            if isinstance(item, AIMessage) and item.content:
                message = str(item.content)
                break
        return AgentResponse(
            status=result.get("response_status") or "completed",
            message=message,
            thread_id=thread_id,
            state=result,
        )
