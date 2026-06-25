import logging
import os
import re
import atexit
from typing import Any, Callable, List, Optional

from src.core.config import config

logger = logging.getLogger("MemoryService")

SENSITIVE_PATTERN = re.compile(
    r"\b(pin|password|api[_ -]?key|blood type|medical|dị ứng|nhóm máu|mã pin)\b",
    re.IGNORECASE,
)


class _DropNoisyMem0Warning(logging.Filter):
    def filter(self, record):
        message = record.getMessage()
        return (
            "does not support keyword search" not in message
            and "Failed to load spaCy" not in message
        )


class NvidiaOpenAIEmbedding:
    """OpenAI-compatible embedder that adds NVIDIA NIM's asymmetric input_type."""

    def __init__(self, config):
        from openai import OpenAI

        self.config = config
        self.config.model = self.config.model or "nvidia/nv-embedqa-e5-v5"
        self.client = OpenAI(
            api_key=self.config.api_key or os.getenv("OPENAI_API_KEY"),
            base_url=self.config.openai_base_url or os.getenv("OPENAI_BASE_URL"),
        )

    @staticmethod
    def _input_type(memory_action: Optional[str]) -> str:
        return "query" if memory_action == "search" else "passage"

    def embed(self, text: str, memory_action: Optional[str] = None):
        kwargs = {
            "input": [text.replace("\n", " ")],
            "model": self.config.model,
            "encoding_format": "float",
            "extra_body": {"input_type": self._input_type(memory_action)},
        }
        if self.config.embedding_dims is not None:
            kwargs["dimensions"] = self.config.embedding_dims
        return self.client.embeddings.create(**kwargs).data[0].embedding

    def embed_batch(self, texts, memory_action="add"):
        kwargs = {
            "input": [text.replace("\n", " ") for text in texts],
            "model": self.config.model,
            "encoding_format": "float",
            "extra_body": {"input_type": self._input_type(memory_action)},
        }
        if self.config.embedding_dims is not None:
            kwargs["dimensions"] = self.config.embedding_dims
        response = self.client.embeddings.create(**kwargs)
        return [item.embedding for item in sorted(response.data, key=lambda item: item.index)]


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
            result = self._client().search(query, filters={"user_id": driver_id})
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

    def get_all(self, driver_id: str) -> List[str]:
        if not self.enabled or not driver_id:
            return []
        try:
            result = self._client().get_all(filters={"user_id": driver_id})
            records = result.get("results", []) if isinstance(result, dict) else result
            memories: List[str] = []
            for record in records or []:
                if isinstance(record, dict):
                    text = record.get("memory") or record.get("text")
                else:
                    text = str(record)
                if text:
                    memories.append(text)
            return memories
        except Exception as exc:
            logger.warning("Mem0 get_all failed: %s", exc)
            return []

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
        os.environ.setdefault("MEM0_TELEMETRY", "False")
        os.environ.setdefault("HF_HUB_DISABLE_SYMLINKS_WARNING", "1")
        os.makedirs(os.environ["MEM0_DIR"], exist_ok=True)
        try:
            from mem0 import Memory
            from mem0.utils.factory import EmbedderFactory
        except ImportError as exc:
            raise RuntimeError("Install mem0ai to enable long-term memory") from exc

        embedding_base_url = config.base_url_for_role("embedding")
        if "nvidia" in embedding_base_url.lower() or config.EMBEDDING_MODEL_NAME.startswith("nvidia/"):
            EmbedderFactory.provider_to_class["openai"] = "src.agent.memory.NvidiaOpenAIEmbedding"
        mem0_warning_filter = _DropNoisyMem0Warning()
        logging.getLogger("mem0.memory.main").addFilter(mem0_warning_filter)
        logging.getLogger("mem0.utils.spacy_models").addFilter(mem0_warning_filter)

        memory_config = {
            "llm": {
                "provider": "openai",
                "config": {
                    "model": config.MODEL_NAME,
                    "api_key": config.api_key_for_role("main"),
                    "openai_base_url": config.base_url_for_role("main"),
                },
            },
            "embedder": {
                "provider": "openai",
                "config": {
                    "model": config.EMBEDDING_MODEL_NAME,
                    "api_key": config.api_key_for_role("embedding"),
                    "openai_base_url": embedding_base_url,
                },
            },
            "vector_store": MemoryService._vector_store_config(),
        }
        memory = Memory.from_config(memory_config)
        if config.MEM0_VECTOR_STORE == "qdrant":
            atexit.register(MemoryService._close_memory, memory)
        return memory

    @staticmethod
    def _close_memory(memory) -> None:
        vector_store = getattr(memory, "vector_store", None)
        client = getattr(vector_store, "client", None)
        close = getattr(client, "close", None)
        if close:
            close()

    @staticmethod
    def _vector_store_config():
        if config.MEM0_VECTOR_STORE == "qdrant":
            return {
                "provider": "qdrant",
                "config": {
                    "collection_name": config.MEM0_COLLECTION,
                    "path": config.MEM0_STORE_PATH,
                    "embedding_model_dims": config.MEM0_EMBEDDING_DIMS,
                    "on_disk": True,
                },
            }
        return {
            "provider": "chroma",
            "config": {
                "collection_name": config.MEM0_COLLECTION,
                "path": config.MEM0_STORE_PATH,
            },
        }
