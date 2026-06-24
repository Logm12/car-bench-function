import logging
from enum import Enum
from typing import Callable, List, Literal, Optional

from langchain_core.messages import HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict, Field, create_model, model_validator

from src.agent.llm import create_chat_model
from src.core.config import config
from src.tools.registry import ToolRegistry, registry

logger = logging.getLogger("DecisionService")


class DecisionChoice(str, Enum):
    CALL_TOOLS = "CALL_TOOLS"
    ANSWER_DIRECTLY = "ANSWER_DIRECTLY"
    ASK_FOLLOW_UP = "ASK_FOLLOW_UP"
    CANNOT_ANSWER_WITH_AVAILABLE_TOOLS = "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS"


class SelectionStatus(str, Enum):
    SELECTED = "SELECTED"
    AMBIGUOUS = "AMBIGUOUS"
    NO_MATCH = "NO_MATCH"


class When2CallDecision(BaseModel):
    """Runtime adaptation of the four-way decision task in When2Call, Sec. 3."""

    model_config = ConfigDict(extra="forbid")
    choice: DecisionChoice
    missing_information: List[str] = Field(default_factory=list)
    clarification_question: Optional[str] = None

    @model_validator(mode="after")
    def normalize_follow_up(self):
        if self.choice == DecisionChoice.ASK_FOLLOW_UP and not self.clarification_question:
            self.clarification_question = "Anh/chị có thể nói rõ thêm yêu cầu không ạ?"
        return self


class ToolSelectionDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: SelectionStatus
    selected_tools: List[str] = Field(default_factory=list)

    @model_validator(mode="after")
    def validate_selection(self):
        if self.status == SelectionStatus.SELECTED and not self.selected_tools:
            raise ValueError("selected_tools cannot be empty when status is SELECTED")
        if self.status != SelectionStatus.SELECTED and self.selected_tools:
            raise ValueError("selected_tools must be empty unless status is SELECTED")
        return self


DECISION_PROMPT = """You are the When2Call decision gate for an in-car assistant.
Choose exactly one option:
- CALL_TOOLS: one or more available tools are needed and the request is sufficiently clear.
- ANSWER_DIRECTLY: answer conversationally without tools.
- ASK_FOLLOW_UP: required information is missing or the request is ambiguous.
- CANNOT_ANSWER_WITH_AVAILABLE_TOOLS: the request cannot be completed with the listed tools.
Do not invent tool capabilities. Do not provide hidden reasoning.
"""

SELECTOR_PROMPT = """Select the exact registered tools needed for the request.
Choose multiple tools only when the user explicitly requests independent actions.
Return AMBIGUOUS if the request does not identify a clear capability and NO_MATCH if no tool applies.
Never invent a tool name.
"""


class DecisionService:
    def __init__(
        self,
        tool_registry: ToolRegistry = registry,
        llm_factory: Callable = create_chat_model,
        max_model_retries: int = 1,
    ):
        self.registry = tool_registry
        self.llm_factory = llm_factory
        self.max_model_retries = max_model_retries

    def decide(self, conversation: str, memory_context: str = "") -> When2CallDecision:
        tool_summary = self._tool_summary()
        user_prompt = (
            f"Available capabilities:\n{tool_summary}\n\n"
            f"Relevant driver memory:\n{memory_context or '(none)'}\n\n"
            f"Conversation:\n{conversation}"
        )
        return self._invoke_with_fallback(
            config.DECISION_MODEL_NAME,
            When2CallDecision,
            [SystemMessage(content=DECISION_PROMPT), HumanMessage(content=user_prompt)],
            When2CallDecision(
                choice=DecisionChoice.ASK_FOLLOW_UP,
                clarification_question="Anh/chị có thể nói rõ yêu cầu cần thực hiện không ạ?",
            ),
        )

    def select_tools(self, conversation: str) -> ToolSelectionDecision:
        tool_names = self.registry.list_tool_names()
        if not tool_names:
            return ToolSelectionDecision(status=SelectionStatus.NO_MATCH)

        tool_name_literal = Literal.__getitem__(tuple(tool_names))
        constrained_model = create_model(
            "RegistryToolSelectionDecision",
            __base__=ToolSelectionDecision,
            selected_tools=(List[tool_name_literal], Field(default_factory=list)),
        )
        prompt = f"Registered tools:\n{self._tool_summary()}\n\nConversation:\n{conversation}"
        result = self._invoke_with_fallback(
            config.SELECTOR_MODEL_NAME,
            constrained_model,
            [SystemMessage(content=SELECTOR_PROMPT), HumanMessage(content=prompt)],
            constrained_model(status=SelectionStatus.AMBIGUOUS),
        )
        return ToolSelectionDecision.model_validate(result.model_dump())

    def _invoke_with_fallback(self, model_name, schema, messages, fallback):
        for attempt in range(self.max_model_retries + 1):
            try:
                llm = self.llm_factory(model_name)
                structured_llm = llm.with_structured_output(schema, method="function_calling")
                raw_result = structured_llm.invoke(messages)
                if isinstance(raw_result, BaseModel):
                    return schema.model_validate(raw_result.model_dump())
                return schema.model_validate(raw_result)
            except Exception as exc:
                logger.warning("Structured decision attempt %s failed: %s", attempt + 1, exc)
        return fallback

    def _tool_summary(self) -> str:
        lines = []
        for schema in self.registry.list_schemas():
            function_schema = schema["function"]
            lines.append(f"- {function_schema['name']}: {function_schema.get('description', '')}")
        return "\n".join(lines)
