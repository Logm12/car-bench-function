from langchain_openai import ChatOpenAI

from src.core.config import config


def create_chat_model(model_name: str = None) -> ChatOpenAI:
    """Create an OpenAI-compatible chat client backed by NVIDIA NIM."""
    config.validate()
    return ChatOpenAI(
        api_key=config.NVIDIA_API_KEY,
        base_url=config.OPENAI_BASE_URL,
        model=model_name or config.MODEL_NAME,
        temperature=0.0,
        max_tokens=config.MAX_OUTPUT_TOKENS,
    )
