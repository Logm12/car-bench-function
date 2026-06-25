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
    OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://integrate.api.nvidia.com/v1")
    MODEL_NAME = os.getenv("MODEL_NAME", "meta/llama-3.1-70b-instruct")
    DECISION_MODEL_NAME = os.getenv("DECISION_MODEL_NAME", MODEL_NAME)
    SELECTOR_MODEL_NAME = os.getenv("SELECTOR_MODEL_NAME", MODEL_NAME)
    GUARD_MODEL_NAME = os.getenv("GUARD_MODEL_NAME", "meta/llama-guard-3-8b")
    EMBEDDING_MODEL_NAME = os.getenv("EMBEDDING_MODEL_NAME", "nvidia/nv-embedqa-e5-v5")
    MODEL_API_KEY = os.getenv("MODEL_API_KEY") or NVIDIA_API_KEY or OPENAI_API_KEY
    DECISION_MODEL_API_KEY = os.getenv("DECISION_MODEL_API_KEY") or MODEL_API_KEY
    SELECTOR_MODEL_API_KEY = os.getenv("SELECTOR_MODEL_API_KEY") or MODEL_API_KEY
    GUARD_MODEL_API_KEY = os.getenv("GUARD_MODEL_API_KEY") or MODEL_API_KEY
    EMBEDDING_MODEL_API_KEY = os.getenv("EMBEDDING_MODEL_API_KEY") or MODEL_API_KEY
    MODEL_BASE_URL = os.getenv("MODEL_BASE_URL") or OPENAI_BASE_URL
    DECISION_MODEL_BASE_URL = os.getenv("DECISION_MODEL_BASE_URL") or MODEL_BASE_URL
    SELECTOR_MODEL_BASE_URL = os.getenv("SELECTOR_MODEL_BASE_URL") or MODEL_BASE_URL
    GUARD_MODEL_BASE_URL = os.getenv("GUARD_MODEL_BASE_URL") or MODEL_BASE_URL
    EMBEDDING_MODEL_BASE_URL = os.getenv("EMBEDDING_MODEL_BASE_URL") or MODEL_BASE_URL
    MEM0_ENABLED = _env_bool("MEM0_ENABLED", False)
    MEM0_DIR = os.getenv("MEM0_DIR", ".memory/mem0_config")
    MEM0_VECTOR_STORE = os.getenv("MEM0_VECTOR_STORE", "qdrant")
    MEM0_STORE_PATH = os.getenv("MEM0_STORE_PATH", ".memory/qdrant")
    MEM0_COLLECTION = os.getenv("MEM0_COLLECTION", "car_agent_memory")
    MEM0_EMBEDDING_DIMS = int(os.getenv("MEM0_EMBEDDING_DIMS", "1024"))
    MESSAGE_HISTORY_LIMIT = int(os.getenv("MESSAGE_HISTORY_LIMIT", "10"))
    MAX_REFINEMENT_ATTEMPTS = int(os.getenv("MAX_REFINEMENT_ATTEMPTS", "3"))
    MAX_OUTPUT_TOKENS = int(os.getenv("MAX_OUTPUT_TOKENS", "512"))

    _ROLE_API_KEY_FIELDS = {
        "main": ("MODEL_API_KEY", "MODEL_API_KEY"),
        "decision": ("DECISION_MODEL_API_KEY", "DECISION_MODEL_API_KEY"),
        "selector": ("SELECTOR_MODEL_API_KEY", "SELECTOR_MODEL_API_KEY"),
        "guard": ("GUARD_MODEL_API_KEY", "GUARD_MODEL_API_KEY"),
        "embedding": ("EMBEDDING_MODEL_API_KEY", "EMBEDDING_MODEL_API_KEY"),
    }
    _ROLE_BASE_URL_FIELDS = {
        "main": "MODEL_BASE_URL",
        "decision": "DECISION_MODEL_BASE_URL",
        "selector": "SELECTOR_MODEL_BASE_URL",
        "guard": "GUARD_MODEL_BASE_URL",
        "embedding": "EMBEDDING_MODEL_BASE_URL",
    }

    @classmethod
    def api_key_for_role(cls, role: str = "main") -> str:
        field_name, _ = cls._ROLE_API_KEY_FIELDS.get(role, cls._ROLE_API_KEY_FIELDS["main"])
        return getattr(cls, field_name)

    @classmethod
    def base_url_for_role(cls, role: str = "main") -> str:
        field_name = cls._ROLE_BASE_URL_FIELDS.get(role, cls._ROLE_BASE_URL_FIELDS["main"])
        return getattr(cls, field_name)

    @classmethod
    def validate(cls, role: str = "main"):
        if not cls.api_key_for_role(role):
            _, env_name = cls._ROLE_API_KEY_FIELDS.get(role, cls._ROLE_API_KEY_FIELDS["main"])
            raise ValueError(
                f"Thiếu API key cho model role '{role}'. "
                f"Vui lòng thiết lập {env_name}, MODEL_API_KEY, NVIDIA_API_KEY hoặc OPENAI_API_KEY trong file .env"
            )

config = Config()
