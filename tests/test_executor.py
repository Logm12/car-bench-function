import unittest
from src.tools.registry import ToolRegistry
from src.tools.executor import ToolExecutor, RecoverableError
import src.tools.implementations  # Trigger tool registration


class TestToolExecutor(unittest.TestCase):
    def setUp(self):
        self.test_registry = ToolRegistry()
        self.executor = ToolExecutor(default_max_retries=2, default_retry_delay_sec=0.01)

    def test_execute_unregistered_tool(self):
        # Using registry search since executor references global registry, 
        # let's mock or use the global registry for execution test
        result = self.executor.execute("non_existent_tool_name", {})
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_code"], "TOOL_NOT_FOUND")

    def test_successful_execution(self):
        from src.tools.registry import registry
        # We can use the registered vehicle_control or multimedia_control
        result = self.executor.execute("multimedia_control", {"command": "play", "media_type": "music"})
        self.assertEqual(result["status"], "success")
        self.assertEqual(result["data"]["command"], "play")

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

    def test_fatal_error_fails_immediately(self):
        # Seat temperature level 10 (triggers ValueError, failing execution immediately)
        result = self.executor.execute("vehicle_control", {
            "system": "seat",
            "device": "seat_heat",
            "value": "10"
        })
        self.assertEqual(result["status"], "error")
        self.assertEqual(result["error_code"], "EXECUTION_FAILED")

if __name__ == "__main__":
    unittest.main()
