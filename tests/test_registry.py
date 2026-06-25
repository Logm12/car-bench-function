import unittest
from src.tools.registry import ToolRegistry, register_tool, registry
import src.tools.implementations  # Trigger tool registration


class TestToolRegistry(unittest.TestCase):
    def setUp(self):
        self.custom_registry = ToolRegistry()

    def test_tool_registration(self):
        schema = {
            "type": "function",
            "function": {
                "name": "test_dummy_tool",
                "description": "A dummy tool for testing registration.",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "param": {"type": "string"}
                    }
                }
            }
        }

        @self.custom_registry.register(schema)
        def dummy_func(param):
            return f"Result: {param}"

        self.assertIn("test_dummy_tool", self.custom_registry.list_tool_names())
        
        # Verify function and schema retrieval
        func = self.custom_registry.get_tool("test_dummy_tool")
        self.assertEqual(func("hello"), "Result: hello")
        
        retrieved_schema = self.custom_registry.get_schema("test_dummy_tool")
        self.assertEqual(retrieved_schema, schema)

    def test_missing_name_in_schema(self):
        invalid_schema = {
            "type": "function",
            "function": {
                "description": "Schema without name"
            }
        }
        with self.assertRaises(ValueError):
            @self.custom_registry.register(invalid_schema)
            def dummy_func():
                pass

    def test_global_registry(self):
        # Verify global registry has registered some actual car tools
        names = registry.list_tool_names()
        self.assertIn("climate_control", names)
        self.assertIn("media_control", names)
        self.assertIn("battery_soc", names)
        self.assertIn("navigation_route_planner", names)
        self.assertIn("charging_reservation_system", names)
        self.assertEqual(len(names), 20)

    def test_metadata_and_filtered_schemas(self):
        definition = registry.get_definition("emergency_sos_trigger")
        self.assertFalse(definition.read_only)
        self.assertTrue(definition.requires_confirmation({"severity": "critical"}))
        schemas = registry.list_schemas(["weather_assistant", "web_search", "unknown"])
        self.assertEqual([item["function"]["name"] for item in schemas], ["weather_assistant", "web_search"])

if __name__ == "__main__":
    unittest.main()
