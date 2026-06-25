import unittest

from src.agent.llm import call_llm_factory
from src.core.config import config


class TestLlmConfig(unittest.TestCase):
    def test_role_specific_key_and_base_url_override_main(self):
        config_class = type(config)
        fields = [
            "MODEL_API_KEY",
            "GUARD_MODEL_API_KEY",
            "MODEL_BASE_URL",
            "GUARD_MODEL_BASE_URL",
        ]
        original = {field: getattr(config_class, field) for field in fields}
        try:
            config_class.MODEL_API_KEY = "main-key"
            config_class.GUARD_MODEL_API_KEY = "guard-key"
            config_class.MODEL_BASE_URL = "https://main.example/v1"
            config_class.GUARD_MODEL_BASE_URL = "https://guard.example/v1"

            self.assertEqual(config.api_key_for_role("main"), "main-key")
            self.assertEqual(config.api_key_for_role("guard"), "guard-key")
            self.assertEqual(config.base_url_for_role("main"), "https://main.example/v1")
            self.assertEqual(config.base_url_for_role("guard"), "https://guard.example/v1")
        finally:
            for field, value in original.items():
                setattr(config_class, field, value)

    def test_call_llm_factory_passes_role_when_supported(self):
        calls = []

        def factory(model_name, role="main"):
            calls.append((model_name, role))
            return object()

        call_llm_factory(factory, "guard-model", role="guard")

        self.assertEqual(calls, [("guard-model", "guard")])

    def test_call_llm_factory_keeps_legacy_single_argument_factories(self):
        calls = []

        def factory(model_name):
            calls.append(model_name)
            return object()

        call_llm_factory(factory, "decision-model", role="decision")

        self.assertEqual(calls, ["decision-model"])


if __name__ == "__main__":
    unittest.main()
