import inspect
from typing import Callable

from langchain_openai import ChatOpenAI

from src.core.config import config


def create_chat_model(model_name: str = None, role: str = "main") -> ChatOpenAI:
    """Create an OpenAI-compatible chat client for a configured model role."""
    config.validate(role)
    return ChatOpenAI(
        api_key=config.api_key_for_role(role),
        base_url=config.base_url_for_role(role),
        model=model_name or config.MODEL_NAME,
        temperature=0.0,
        max_tokens=config.MAX_OUTPUT_TOKENS,
    )


def call_llm_factory(llm_factory: Callable, model_name: str = None, role: str = "main"):
    """Call injected factories without breaking older test doubles that accept only model_name."""
    try:
        parameters = inspect.signature(llm_factory).parameters
    except (TypeError, ValueError):
        return llm_factory(model_name, role=role)
    accepts_role = "role" in parameters or any(
        param.kind == inspect.Parameter.VAR_KEYWORD for param in parameters.values()
    )
    if accepts_role:
        return llm_factory(model_name, role=role)
    return llm_factory(model_name)
