import unittest
from src.tools.registry import ToolRegistry
from src.tools.executor import ToolExecutor, RecoverableError
import src.tools.implementations  # Trigger tool registration
from src.state.vehicle_state_store import vehicle_state_store


class TestToolExecutor(unittest.TestCase):
    def setUp(self):
        self.test_registry = ToolRegistry()
        self.executor = ToolExecutor(default_max_retries=2, default_retry_delay_sec=0.01)
        vehicle_state_store.reset()

    def test_execute_unregistered_tool(self):
        # Using registry search since executor references global registry, 
        # let's mock or use the global registry for execution test
        result = self.executor.execute("non_existent_tool_name", {})
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_code"], "TOOL_NOT_FOUND")

    def test_successful_execution(self):
        from src.tools.registry import registry
        # We can use the registered climate/media tools.
        result = self.executor.execute(
            "media_control",
            {"command": "play", "media_type": "music", "target": "Lac Troi"},
        )
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["data"]["command"], "play")

    def test_battery_soc_reads_vehicle_state_fixture(self):
        result = self.executor.execute("battery_soc", {"state_id": "driver_vs_003"})
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["data"]["battery_soc"], 20)
        self.assertEqual(result["data"]["range_km"], 80)

    def test_vehicle_control_updates_runtime_state_store(self):
        result = self.executor.execute(
            "climate_control",
            {"device": "fan", "value": "6"},
            context={"vehicle_state_id": "driver_vs_003"},
        )

        self.assertEqual(result["status"], "success")
        self.assertEqual(result["data"]["state_delta"], {"climate": {"fan_speed": 6}})
        self.assertEqual(result["data"]["vehicle_state"]["state_id"], "driver_vs_003")
        self.assertEqual(result["data"]["vehicle_state"]["climate"]["fan_speed"], 6)

    def test_multimedia_play_requires_target(self):
        result = self.executor.execute("media_control", {"command": "play", "media_type": "music"})
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_code"], "INVALID_ARGUMENTS")

    def test_retry_on_recoverable_error(self):
        from src.tools.registry import registry
        
        # Call route planner with "RetryTest" destination to trigger RecoverableError
        # Route planner will raise error twice, and succeed on the 3rd.
        # Since default max_retries is 3 for the route planner (defined on it), it should succeed!
        result = self.executor.execute("navigation_route_planner", {
            "dest_lat": 21.0,
            "dest_lng": 105.0,
            "dest_name": "RetryTest"
        })
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["data"]["destination"], "RetryTest")

    def test_invalid_vehicle_value_fails_validation(self):
        result = self.executor.execute("seat_control", {
            "device": "seat_heat",
            "value": "10"
        })
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_code"], "INVALID_ARGUMENTS")

    def test_tool_returned_error_is_not_wrapped_as_success(self):
        from src.tools.registry import register_tool, registry

        schema = {
            "type": "function",
            "function": {
                "name": "test_business_error_tool",
                "description": "Test tool.",
                "parameters": {"type": "object", "properties": {}},
            },
        }

        @register_tool(schema)
        def test_business_error_tool():
            return {"status": "error", "message": "business rule rejected the request"}

        try:
            result = self.executor.execute("test_business_error_tool", {})
            self.assertEqual(result["status"], "error")
            self.assertEqual(result["error_code"], "TOOL_EXECUTION_ERROR")
        finally:
            registry._tools.pop("test_business_error_tool", None)
            registry._schemas.pop("test_business_error_tool", None)
            registry._definitions.pop("test_business_error_tool", None)

if __name__ == "__main__":
    unittest.main()
