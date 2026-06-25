import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


def _env_bool(name: str, default: bool = False) -> bool:
    value = os.getenv(name)
    if value is None:
        return default
    return value.strip().lower() in {"1", "true", "yes", "on"}

class Config:
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://integrate.api.nvidia.com/v1")
    MODEL_NAME = os.getenv("MODEL_NAME", "meta/llama-3.1-70b-instruct")
    DECISION_MODEL_NAME = os.getenv("DECISION_MODEL_NAME", MODEL_NAME)
    SELECTOR_MODEL_NAME = os.getenv("SELECTOR_MODEL_NAME", MODEL_NAME)
    GUARD_MODEL_NAME = os.getenv("GUARD_MODEL_NAME", "meta/llama-guard-3-8b")
    EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "nvidia/nv-embedqa-e5-v5")
    MEM0_ENABLED = _env_bool("MEM0_ENABLED", False)
    MEM0_DIR = os.getenv("MEM0_DIR", ".memory/mem0_config")
    MEM0_VECTOR_STORE = os.getenv("MEM0_VECTOR_STORE", "qdrant")
    MEM0_STORE_PATH = os.getenv("MEM0_STORE_PATH", ".memory/qdrant")
    MEM0_COLLECTION = os.getenv("MEM0_COLLECTION", "car_agent_memory")
    MEM0_EMBEDDING_DIMS = int(os.getenv("MEM0_EMBEDDING_DIMS", "1024"))
    SESSION_STORE_PROVIDER = os.getenv("SESSION_STORE_PROVIDER", "sqlite").strip().lower()
    SESSION_DB_PATH = os.getenv("SESSION_DB_PATH", ".memory/car_agent_sessions.sqlite")
    SESSION_REMOTE_URL = os.getenv("SESSION_REMOTE_URL", "")
    SESSION_REMOTE_TOKEN = os.getenv("SESSION_REMOTE_TOKEN", "")
    MESSAGE_HISTORY_LIMIT = int(os.getenv("MESSAGE_HISTORY_LIMIT", "10"))
    MAX_REFINEMENT_ATTEMPTS = int(os.getenv("MAX_REFINEMENT_ATTEMPTS", "3"))
    MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "512"))

    @classmethod
    def validate(cls):
        if not cls.NVIDIA_API_KEY:
            raise ValueError("Thiếu biến môi trường NVIDIA_API_KEY. Vui lòng thiết lập trong file .env")

config = Config()
