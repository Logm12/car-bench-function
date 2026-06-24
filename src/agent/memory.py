import logging
import os
import re
from typing import Any, Callable, List, Optional

from src.core.config import config

logger = logging.getLogger("MemoryService")

SENSITIVE_PATTERN = re.compile(
    r"\b(pin|password|api[_ -]?key|blood type|medical|dị ứng|nhóm máu|mã pin)\b",
    re.IGNORECASE,
)


class MemoryService:
    """Mem0 OSS adapter based on the memory pipeline in arXiv:2504.19413, Sec. 3."""

    def __init__(self, memory_factory: Optional[Callable[[], Any]] = None, enabled: Optional[bool] = None):
        self.enabled = config.MEM0_ENABLED if enabled is None else enabled
        self.memory_factory = memory_factory or self._build_memory
        self._memory = None

    def search(self, query: str, driver_id: str) -> str:
        if not self.enabled or not query or not driver_id:
            return ""
        try:
            result = self._client().search(query, user_id=driver_id)
            records = result.get("results", []) if isinstance(result, dict) else result
            memories: List[str] = []
            for record in records or []:
                if isinstance(record, dict):
                    text = record.get("memory") or record.get("text")
                else:
                    text = str(record)
                if text:
                    memories.append(text)
            return "\n".join(f"- {item}" for item in memories[:5])
        except Exception as exc:
            logger.warning("Mem0 search failed: %s", exc)
            return ""

    def remember(self, user_text: str, assistant_text: str, driver_id: str) -> bool:
        if not self.enabled or not driver_id:
            return False
        combined = f"{user_text}\n{assistant_text}"
        if SENSITIVE_PATTERN.search(combined):
            logger.info("Skipped sensitive turn for driver memory")
            return False
        try:
            self._client().add(
                [
                    {"role": "user", "content": user_text},
                    {"role": "assistant", "content": assistant_text},
                ],
                user_id=driver_id,
            )
            return True
        except Exception as exc:
            logger.warning("Mem0 write failed: %s", exc)
            return False

    def _client(self):
        if self._memory is None:
            self._memory = self.memory_factory()
        return self._memory

    @staticmethod
    def _build_memory():
        os.environ.setdefault("MEM0_DIR", config.MEM0_DIR)
        os.makedirs(os.environ["MEM0_DIR"], exist_ok=True)
        try:
            from mem0 import Memory
        except ImportError as exc:
            raise RuntimeError("Install mem0ai to enable long-term memory") from exc

        memory_config = {
            "llm": {
                "provider": "openai",
                "config": {
                    "model": config.MODEL_NAME,
                    "api_key": config.NVIDIA_API_KEY,
                    "openai_base_url": config.OPENAI_BASE_URL,
                },
            },
            "embedder": {
                "provider": "openai",
                "config": {
                    "model": config.EMBEDDING_MODEL_NAME,
                    "api_key": config.NVIDIA_API_KEY,
                    "openai_base_url": config.OPENAI_BASE_URL,
                },
            },
            "vector_store": {
                "provider": "chroma",
                "config": {
                    "collection_name": config.MEM0_COLLECTION,
                    "path": config.MEM0_STORE_PATH,
                },
            },
        }
        return Memory.from_config(memory_config)
