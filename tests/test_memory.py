import unittest

from src.agent.memory import MemoryService


class FakeMemory:
    def __init__(self):
        self.added = []

    def search(self, query, user_id):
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

    def test_safe_preference_is_stored(self):
        stored = self.service.remember("Tôi thích điều hòa 24 độ", "Đã ghi nhận", "driver-a")
        self.assertTrue(stored)
        self.assertEqual(self.backend.added[0][0], "driver-a")

    def test_sensitive_turn_is_not_stored(self):
        stored = self.service.remember("Mã PIN của tôi là 1234", "Đã hiểu", "driver-a")
        self.assertFalse(stored)
        self.assertEqual(self.backend.added, [])


if __name__ == "__main__":
    unittest.main()
