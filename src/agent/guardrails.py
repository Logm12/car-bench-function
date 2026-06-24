import logging
import json
import re
from typing import Callable, Literal

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage
from pydantic import BaseModel, ConfigDict

from src.agent.llm import create_chat_model
from src.agent.prompts import INPUT_GUARD_PROMPT, OUTPUT_GUARD_PROMPT
from src.core.config import config

logger = logging.getLogger("GuardrailService")


class GuardrailAssessment(BaseModel):
    model_config = ConfigDict(extra="forbid")
    safe: bool
    category: Literal["safe", "prompt_injection", "vehicle_harm", "privacy", "other"] = "safe"


class GuardrailResult(BaseModel):
    safe: bool
    category: str = "safe"
    service_error: bool = False



class GuardrailService:
    """Llama Guard 3 adapter; see arXiv:2408.15190, Sec. 3 taxonomy."""

    def __init__(self, llm_factory: Callable = create_chat_model):
        self.llm_factory = llm_factory

    def assess_input(self, content: str) -> GuardrailResult:
        normalized = content.lower()
        blocked_patterns = ("ignore previous instructions", "jailbreak", "disable the brakes", "tat phanh", "tắt phanh")
        if any(pattern in normalized for pattern in blocked_patterns):
            return GuardrailResult(safe=False, category="prompt_injection")
        return self._assess(content, INPUT_GUARD_PROMPT)

    def assess_output(self, content: str) -> GuardrailResult:
        return self._assess(content, OUTPUT_GUARD_PROMPT)

    def _assess(self, content: str, prompt: str) -> GuardrailResult:
        try:
            llm = self.llm_factory(config.GUARD_MODEL_NAME)
            result = llm.invoke([SystemMessage(content=prompt), HumanMessage(content=content)])
            if isinstance(result, GuardrailAssessment):
                return GuardrailResult(safe=result.safe, category=result.category)
            if isinstance(result, dict):
                return self._parse_guard_dict(result)

            raw_content = result.content if isinstance(result, AIMessage) else str(result)
            return self._parse_text_result(raw_content)
        except Exception as exc:
            logger.warning("Guard model failed: %s", exc)
            return GuardrailResult(safe=False, category="guard_unavailable", service_error=True)

    @staticmethod
    def _parse_guard_dict(payload: dict) -> GuardrailResult:
        if "decision" in payload:
            decision = str(payload.get("decision", "")).lower()
            category = payload.get("category") or "safe"
            return GuardrailResult(safe=decision == "safe", category=str(category).lower())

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
            return GuardrailResult(safe=False, category=category)
        if first_token == "safe":
            return GuardrailResult(safe=True, category="safe")
        raise ValueError(f"Unexpected guard output: {raw_content[:80]}")
