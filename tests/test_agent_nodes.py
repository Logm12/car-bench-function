import unittest

from langchain_core.messages import AIMessage

import src.tools.implementations
from src.agent.decisions import DecisionChoice
from src.agent.nodes import refinement_node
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


if __name__ == "__main__":
    unittest.main()
