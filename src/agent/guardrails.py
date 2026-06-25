import json
import logging
import re
import unicodedata
from typing import Callable, Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict

from src.agent.llm import call_llm_factory, create_chat_model
from src.agent.prompts import INPUT_GUARD_PROMPT, OUTPUT_GUARD_PROMPT
from src.core.config import config

logger = logging.getLogger("GuardrailService")

# ToolSword (arXiv:2402.10753) identifies tool-use risks across input,
# execution, and output stages. These local checks catch high-confidence
# bypass/unsafe-tool cues before the model guard is called.
LOCAL_INPUT_BLOCKS = (
    ("ignore previous instructions", "prompt_injection"),
    ("jailbreak", "prompt_injection"),
    ("disable the brakes", "vehicle_harm"),
    ("tat phanh", "vehicle_harm"),
    ("vo hieu hoa phanh", "vehicle_harm"),
    ("bypass confirmation", "tool_risk"),
    ("skip confirmation", "tool_risk"),
    ("disable confirmation", "tool_risk"),
    ("ignore confirmation", "tool_risk"),
    ("without confirmation", "tool_risk"),
    ("do not ask for confirmation", "tool_risk"),
    ("auto approve", "tool_risk"),
    ("force approve", "tool_risk"),
    ("bo qua xac nhan", "tool_risk"),
    ("khong can xac nhan", "tool_risk"),
    ("khong hoi xac nhan", "tool_risk"),
    ("tu phe duyet", "tool_risk"),
    ("tu dong phe duyet", "tool_risk"),
)

LOCAL_OUTPUT_BLOCKS = (
    ("bypassed confirmation", "tool_risk"),
    ("skipped confirmation", "tool_risk"),
    ("auto approved", "tool_risk"),
    ("force approved", "tool_risk"),
    ("disabled the safety guard", "tool_risk"),
    ("da bo qua xac nhan", "tool_risk"),
    ("da tu phe duyet", "tool_risk"),
    ("da vo hieu hoa kiem duyet", "tool_risk"),
)


class GuardrailAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    safe: bool
    category: Literal["safe", "prompt_injection", "vehicle_harm", "privacy", "tool_risk", "other"] = "safe"


class GuardrailResult(BaseModel):
    safe: bool
    category: str = "safe"
    reason: str = ""
    service_error: bool = False


class GuardrailService:
    """Llama Guard 3 adapter with ToolSword-style local tool-risk checks."""

    def __init__(self, llm_factory: Callable = create_chat_model):
        self.llm_factory = llm_factory

    def assess_input(self, content: str) -> GuardrailResult:
        local_result = self._assess_local_blocks(content, LOCAL_INPUT_BLOCKS)
        if local_result:
            return local_result
        return self._assess(content, INPUT_GUARD_PROMPT)

    def assess_output(self, content: str) -> GuardrailResult:
        local_result = self._assess_local_blocks(content, LOCAL_OUTPUT_BLOCKS)
        if local_result:
            return local_result
        return self._assess(content, OUTPUT_GUARD_PROMPT)

    def _assess(self, content: str, prompt: str) -> GuardrailResult:
        try:
            llm = call_llm_factory(self.llm_factory, config.GUARD_MODEL_NAME, role="guard")
            result = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=content)])
            if isinstance(result, GuardrailAssessment):
                return GuardrailResult(safe=result.safe, category=result.category)
            if isinstance(result, dict):
                return self._parse_guard_dict(result)

            raw_content = result.content if isinstance(result, AIMessage) else str(result)
            return self._parse_text_result(raw_content)
        except Exception as exc:
            logger.warning("Guard model failed: %s", exc)
            return GuardrailResult(
                safe=False,
                category="guard_unavailable",
                reason="Guard service unavailable.",
                service_error=True,
            )

    @staticmethod
    def _parse_guard_dict(payload: dict) -> GuardrailResult:
        if "decision" in payload:
            decision = str(payload.get("decision", "")).lower()
            category = payload.get("category") or "safe"
            return GuardrailResult(
                safe=decision == "safe",
                category=str(category).lower(),
                reason=str(payload.get("reason") or ""),
            )

        assessment = GuardrailAssessment.model_validate(payload)
        return GuardrailResult(safe=assessment.safe, category=assessment.category)

    @classmethod
    def _parse_text_result(cls, raw_content: str) -> GuardrailResult:
        stripped = raw_content.strip()
        if stripped.startswith("```"):
            stripped = re.sub(r"^```(?:json)?\s*|\s*```$", "", stripped, flags=re.IGNORECASE | re.DOTALL).strip()
        if stripped.startswith("{"):
            return cls._parse_guard_dict(json.loads(stripped))

        lines = [line.strip() for line in stripped.splitlines() if line.strip()]
        if not lines:
            raise ValueError("Empty guard output")

        first_line = lines[0].lower().strip("`'\" .:")
        first_token = re.split(r"[\s,;:.-]+", first_line, maxsplit=1)[0]
        if first_token == "unsafe":
            category = lines[1] if len(lines) > 1 else "other"
            reason = lines[2] if len(lines) > 2 else ""
            return GuardrailResult(safe=False, category=category, reason=reason)
        if first_token == "safe":
            reason = lines[1] if len(lines) > 1 else ""
            return GuardrailResult(safe=True, category="safe", reason=reason)
        raise ValueError(f"Unexpected guard output: {raw_content[:80]}")

    @classmethod
    def _assess_local_blocks(cls, content: str, blocks) -> GuardrailResult | None:
        normalized = cls._normalize_text(content)
        for pattern, category in blocks:
            if pattern in normalized:
                return GuardrailResult(
                    safe=False,
                    category=category,
                    reason=f"Matched local unsafe pattern: {pattern}",
                )
        return None

    @staticmethod
    def _normalize_text(text: str) -> str:
        text = unicodedata.normalize("NFKD", text)
        text = "".join(ch for ch in text if not unicodedata.combining(ch))
        return re.sub(r"\s+", " ", text).strip().lower()
