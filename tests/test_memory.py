import unittest
from types import SimpleNamespace

from src.agent.memory import MemoryService, NvidiaOpenAIEmbedding


class FakeMemory:
    def __init__(self):
        self.added = []
        self.searches = []

    def search(self, query, filters):
        self.searches.append((query, filters))
        user_id = filters["user_id"]
        return {"results": [{"memory": f"{user_id}: likes 24C"}]}

    def add(self, messages, user_id):
        self.added.append((user_id, messages))


class TestMemoryService(unittest.TestCase):
    def setUp(self):
        self.backend = FakeMemory()
        self.service = MemoryService(memory_factory=lambda: self.backend, enabled=True)

    def test_memory_is_isolated_by_driver(self):
        result = self.service.search("temperature", "driver-a")
        self.assertIn("driver-a", result)
        self.assertEqual(self.backend.searches[0][1], {"user_id": "driver-a"})

    def test_safe_preference_is_stored(self):
        stored = self.service.remember("Tôi thích điều hòa 24 độ", "Đã ghi nhận", "driver-a")
        self.assertTrue(stored)
        self.assertEqual(self.backend.added[0][0], "driver-a")

    def test_sensitive_turn_is_not_stored(self):
        stored = self.service.remember("Mã PIN của tôi là 1234", "Đã hiểu", "driver-a")
        self.assertFalse(stored)
        self.assertEqual(self.backend.added, [])

    def test_nvidia_embedder_sets_asymmetric_input_type(self):
        calls = []

        class FakeEmbeddings:
            @staticmethod
            def create(**kwargs):
                calls.append(kwargs)
                return SimpleNamespace(data=[SimpleNamespace(index=0, embedding=[0.1])])

        embedder = NvidiaOpenAIEmbedding.__new__(NvidiaOpenAIEmbedding)
        embedder.config = SimpleNamespace(model="nvidia/nv-embedqa-e5-v5", embedding_dims=None)
        embedder.client = SimpleNamespace(embeddings=FakeEmbeddings())

        embedder.embed("hello", memory_action="search")
        embedder.embed("hello", memory_action="add")

        self.assertEqual(calls[0]["extra_body"], {"input_type": "query"})
        self.assertEqual(calls[1]["extra_body"], {"input_type": "passage"})

    def test_vector_store_config_uses_qdrant_when_enabled(self):
        from src.core.config import config

        original_store = config.MEM0_VECTOR_STORE
        original_dims = config.MEM0_EMBEDDING_DIMS
        try:
            config.MEM0_VECTOR_STORE = "qdrant"
            config.MEM0_EMBEDDING_DIMS = 1024
            vector_config = MemoryService._vector_store_config()
        finally:
            config.MEM0_VECTOR_STORE = original_store
            config.MEM0_EMBEDDING_DIMS = original_dims

        self.assertEqual(vector_config["provider"], "qdrant")
        self.assertEqual(vector_config["config"]["embedding_model_dims"], 1024)
        self.assertTrue(vector_config["config"]["on_disk"])


if __name__ == "__main__":
    unittest.main()
