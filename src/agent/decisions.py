import logging
import json
import re
import unicodedata
from enum import Enum
from typing import Callable, List, Literal, Optional

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict, Field, create_model, model_validator

from src.agent.llm import call_llm_factory, create_chat_model
from src.agent.prompts import DECISION_PROMPT, SELECTOR_PROMPT
from src.core.config import config
from src.tools.registry import ToolRegistry, registry

logger = logging.getLogger("DecisionService")

DIRECT_RESPONSE_PATTERNS = (
    r"^(xin\s+chao|chao|hello|hi|hey|alo|good\s+morning|good\s+afternoon|good\s+evening)\b.*$",
    r"^(cam\s+on|thanks|thank\s+you)\b.*$",
)

TOOL_ACTION_KEYWORDS = (
    "bat",
    "tat",
    "mo",
    "dong",
    "dan duong",
    "chi duong",
    "den ",
    "tim",
    "phat",
    "choi",
    "nhac",
    "goi",
    "nhan",
    "dat",
    "sac",
    "kich hoat",
    "huy",
    "kiem tra",
    "nhiet do",
    "quat",
    "dieu hoa",
    "valet",
    "sos",
    "khan cap",
    "weather",
    "search",
)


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
    reason: str = ""

    @model_validator(mode="after")
    def normalize_follow_up(self):
        if self.choice == DecisionChoice.ASK_FOLLOW_UP and not self.clarification_question:
            self.clarification_question = "Anh/chị có thể nói rõ thêm yêu cầu không ạ?"
        if not self.reason:
            self.reason = "Routing label selected from user request."
        return self


class ToolSelectionDecision(BaseModel):
    model_config = ConfigDict(extra="forbid")
    status: SelectionStatus
    selected_tools: List[str] = Field(default_factory=list)
    reason: str = ""

    @model_validator(mode="after")
    def validate_selection(self):
        if self.status == SelectionStatus.SELECTED and not self.selected_tools:
            raise ValueError("selected_tools cannot be empty when status is SELECTED")
        if self.status != SelectionStatus.SELECTED and self.selected_tools:
            raise ValueError("selected_tools must be empty unless status is SELECTED")
        if not self.reason:
            self.reason = "Tool selection status derived from registered capabilities."
        return self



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

    def decide(self, conversation: str, memory_context: str = "", disabled_tools: List[str] = None) -> When2CallDecision:
        if self._is_obvious_direct_response(conversation):
            return When2CallDecision(
                choice=DecisionChoice.ANSWER_DIRECTLY,
                reason="Simple greeting or social message needs no tool.",
            )

        tool_summary = self._tool_summary(disabled_tools)
        user_prompt = (
            f"Available capabilities:\n{tool_summary}\n\n"
            f"Relevant driver memory:\n{memory_context or '(none)'}\n\n"
            f"Conversation:\n{conversation}"
        )
        return self._invoke_with_fallback(
            config.DECISION_MODEL_NAME,
            "decision",
            When2CallDecision,
            [SystemMessage(content=DECISION_PROMPT), HumanMessage(content=user_prompt)],
            When2CallDecision(
                choice=DecisionChoice.ASK_FOLLOW_UP,
                clarification_question="Anh/chị có thể nói rõ yêu cầu cần thực hiện không ạ?",
                reason="Decision model failed; asking for clarification safely.",
            ),
        )

    def select_tools(self, conversation: str, disabled_tools: List[str] = None) -> ToolSelectionDecision:
        tool_names = self.registry.list_tool_names()
        if disabled_tools:
            tool_names = [t for t in tool_names if t not in disabled_tools]
            
        if not tool_names:
            return ToolSelectionDecision(
                status=SelectionStatus.NO_MATCH,
                reason="No registered tools are currently available.",
            )

        tool_name_literal = Literal.__getitem__(tuple(tool_names))
        constrained_model = create_model(
            "RegistryToolSelectionDecision",
            __base__=ToolSelectionDecision,
            selected_tools=(List[tool_name_literal], Field(default_factory=list)),
        )
        prompt = f"Registered tools:\n{self._tool_summary(disabled_tools)}\n\nConversation:\n{conversation}"
        result = self._invoke_with_fallback(
            config.SELECTOR_MODEL_NAME,
            "selector",
            constrained_model,
            [SystemMessage(content=SELECTOR_PROMPT), HumanMessage(content=prompt)],
            constrained_model(
                status=SelectionStatus.AMBIGUOUS,
                reason="Selector failed; request needs clarification.",
            ),
        )
        return ToolSelectionDecision.model_validate(result.model_dump())

    def _invoke_with_fallback(self, model_name, role, schema, messages, fallback):
        for attempt in range(self.max_model_retries + 1):
            try:
                llm = call_llm_factory(self.llm_factory, model_name, role=role)
                structured_llm = llm.with_structured_output(schema, method="function_calling")
                raw_result = structured_llm.invoke(messages)
                if isinstance(raw_result, BaseModel):
                    return schema.model_validate(raw_result.model_dump())
                if raw_result is None:
                    raw_result = self._invoke_json_fallback(llm, messages)
                return schema.model_validate(raw_result)
            except Exception as exc:
                logger.warning("Structured decision attempt %s failed: %s", attempt + 1, exc)
        return fallback

    @staticmethod
    def _invoke_json_fallback(llm, messages):
        raw_result = llm.invoke(messages)
        raw_content = raw_result.content if isinstance(raw_result, AIMessage) else str(raw_result)
        stripped = raw_content.strip()
        if stripped.startswith("```"):
            stripped = re.sub(r"^```(?:json)?\s*|\s*```$", "", stripped, flags=re.IGNORECASE | re.DOTALL).strip()
        return json.loads(stripped)

    def _tool_summary(self, disabled_tools: List[str] = None) -> str:
        lines = []
        for schema in self.registry.list_schemas():
            function_schema = schema["function"]
            if disabled_tools and function_schema["name"] in disabled_tools:
                continue
            parameters = function_schema.get("parameters", {})
            required = parameters.get("required", [])
            required_text = f" Required parameters: {', '.join(required)}." if required else ""
            lines.append(f"- {function_schema['name']}: {function_schema.get('description', '')}{required_text}")
        return "\n".join(lines)

    @staticmethod
    def _is_obvious_direct_response(conversation: str) -> bool:
        lines = [line.strip() for line in conversation.splitlines() if line.strip()]
        if not lines:
            return False
        last_line = lines[-1].lower()
        last_line = re.sub(r"^(user|human)\s*:\s*", "", last_line).strip()
        last_line = re.sub(r"[.!?,。…]+$", "", last_line).strip()
        normalized = DecisionService._normalize_text(last_line)
        if len(normalized.split()) > 12:
            return False
        if any(keyword in f"{normalized} " for keyword in TOOL_ACTION_KEYWORDS):
            return False
        return any(re.fullmatch(pattern, normalized) for pattern in DIRECT_RESPONSE_PATTERNS)

    @staticmethod
    def _normalize_text(text: str) -> str:
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        return re.sub(r"\s+", " ", text).strip().lower()
