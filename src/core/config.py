import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Config:
    NVIDIA_API_KEY = os.getenv("NVIDIA_API_KEY", "")
    OPENAI_BASE_URL = os.getenv("OPENAI_BASE_URL", "https://integrate.api.nvidia.com/v1")
    MODEL_NAME = os.getenv("MODEL_NAME", "meta/llama-3.1-70b-instruct")

    @classmethod
    def validate(cls):
        if not cls.NVIDIA_API_KEY:
            raise ValueError("Thiếu biến môi trường NVIDIA_API_KEY. Vui lòng thiết lập trong file .env")

config = Config()
