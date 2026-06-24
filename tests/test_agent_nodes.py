import unittest

import json

from langchain_core.messages import AIMessage, HumanMessage, ToolMessage

import src.tools.implementations
from src.agent.decisions import DecisionChoice
from src.agent.nodes import refinement_node, tool_node
from src.tools.registry import registry


class TestAgentNodes(unittest.TestCase):
    def test_confirmation_policies(self):
        charging = registry.get_definition("charging_reservation_system")
        valet = registry.get_definition("valet_guardian")
        sos = registry.get_definition("emergency_sos_trigger")
        self.assertFalse(charging.requires_confirmation({"action": "search"}))
        self.assertTrue(charging.requires_confirmation({"action": "reserve"}))
        self.assertFalse(charging.changes_state({"action": "search"}))
        self.assertTrue(charging.changes_state({"action": "reserve"}))
        self.assertFalse(valet.requires_confirmation({"action": "status"}))
        self.assertTrue(valet.requires_confirmation({"action": "activate"}))
        self.assertTrue(sos.requires_confirmation({"severity": "low"}))

    def test_missing_argument_routes_to_follow_up(self):
        update = refinement_node(
            {
                "last_error_code": "INVALID_ARGUMENTS",
                "last_error_message": "Parameter 'station_id': Field required",
                "retry_count": 0,
            }
        )
        self.assertEqual(update["decision"], DecisionChoice.ASK_FOLLOW_UP.value)

    def test_invalid_value_consumes_refinement_budget(self):
        update = refinement_node(
            {
                "last_error_code": "INVALID_ARGUMENTS",
                "last_error_message": "seat level must be between 0 and 3",
                "retry_count": 0,
            }
        )
        self.assertEqual(update["retry_count"], 1)

    def test_successful_tools_create_local_summary(self):
        update = refinement_node(
            {
                "last_error_code": None,
                "messages": [
                    ToolMessage(
                        content='{"status":"success","system":"climate","device":"temp","set_value":"22","position":"all"}',
                        tool_call_id="call-1",
                        name="vehicle_control",
                    ),
                    ToolMessage(
                        content='{"status":"success","system":"climate","device":"fan","set_value":"4","position":"all"}',
                        tool_call_id="call-2",
                        name="vehicle_control",
                    ),
                ],
            }
        )
        self.assertEqual(update["response_status"], "completed")
        self.assertEqual(update["selected_tools"], [])
        self.assertIn("climate temp = 22", update["messages"][0].content)
        self.assertIn("climate fan = 4", update["messages"][0].content)

    def test_tool_node_augments_missing_climate_fan_call(self):
        update = tool_node(
            {
                "selected_tools": ["vehicle_control"],
                "messages": [
                    HumanMessage(content="Troi hoi nong, bat dieu hoa len 22 do va quat muc vua nhe."),
                    AIMessage(
                        content="",
                        tool_calls=[
                            {
                                "id": "call-temp",
                                "name": "vehicle_control",
                                "args": {
                                    "system": "climate",
                                    "device": "temp",
                                    "value": "22",
                                    "position": "all",
                                },
                            }
                        ],
                    ),
                ],
            }
        )
        devices = [json.loads(message.content)["device"] for message in update["messages"]]
        values = [json.loads(message.content)["set_value"] for message in update["messages"]]
        self.assertEqual(devices, ["temp", "fan"])
        self.assertEqual(values, ["22", "4"])


if __name__ == "__main__":
    unittest.main()
