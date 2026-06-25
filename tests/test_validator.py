import unittest
from src.tools.validator import validate_arguments
from src.tools.models import (
    ChargingReservationArgs,
    ClimateControlArgs,
    MapViewArgs,
    MediaControlArgs,
    SavedLocationsArgs,
    SeatControlArgs,
    TrafficMonitorArgs,
    ValetGuardianArgs,
    WeatherAssistantArgs,
)

class TestArgumentValidator(unittest.TestCase):
    def setUp(self):
        self.sample_schema = {
            "type": "function",
            "function": {
                "name": "test_service",
                "parameters": {
                    "type": "object",
                    "properties": {
                        "req_str": {"type": "string"},
                        "opt_enum": {"type": "string", "enum": ["yes", "no"]},
                        "req_int": {"type": "integer", "minimum": 1, "maximum": 5},
                        "opt_bool": {"type": "boolean"},
                        "pattern_str": {"type": "string", "pattern": "^[0-9]{4}$"}
                    },
                    "required": ["req_str", "req_int"]
                }
            }
        }

    def test_valid_arguments(self):
        args = {"req_str": "hello", "req_int": 3, "opt_enum": "yes", "opt_bool": True}
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertTrue(is_valid)
        self.assertIsNone(err_msg)
        self.assertEqual(cleaned["req_int"], 3)
        self.assertEqual(cleaned["opt_bool"], True)

    def test_missing_required(self):
        args = {"req_str": "hello"} # missing req_int
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertFalse(is_valid)
        self.assertIn("Missing required parameter: 'req_int'", err_msg)

    def test_invalid_type(self):
        args = {"req_str": "hello", "req_int": "not_an_int"}
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertFalse(is_valid)
        self.assertIn("must be an integer", err_msg)

    def test_type_casting(self):
        # We handle float casting if it represents an integer cleanly
        args = {"req_str": 123, "req_int": 4.0, "opt_bool": "false"}
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertTrue(is_valid)
        self.assertEqual(cleaned["req_str"], "123")
        self.assertEqual(cleaned["req_int"], 4)
        self.assertFalse(cleaned["opt_bool"])

    def test_out_of_bounds_integer(self):
        args = {"req_str": "hello", "req_int": 6} # max is 5
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertFalse(is_valid)
        self.assertIn("is above maximum 5", err_msg)

    def test_invalid_enum(self):
        args = {"req_str": "hello", "req_int": 3, "opt_enum": "maybe"}
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertFalse(is_valid)
        self.assertIn("has invalid value 'maybe'", err_msg)

    def test_regex_pattern(self):
        args = {"req_str": "hello", "req_int": 3, "pattern_str": "1234"}
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertTrue(is_valid)
        
        args = {"req_str": "hello", "req_int": 3, "pattern_str": "123a"} # non-numeric
        is_valid, err_msg, cleaned = validate_arguments(self.sample_schema, args)
        self.assertFalse(is_valid)
        self.assertIn("does not match pattern", err_msg)

    def test_pydantic_rejects_extra_arguments(self):
        schema = {"function": {"parameters": {}}}
        is_valid, err_msg, cleaned = validate_arguments(
            schema,
            {"action": "search", "invented": True},
            ChargingReservationArgs,
        )
        self.assertFalse(is_valid)
        self.assertIn("invented", err_msg)

    def test_pydantic_conditional_requirement(self):
        schema = {"function": {"parameters": {}}}
        is_valid, err_msg, cleaned = validate_arguments(
            schema,
            {"action": "reserve"},
            ChargingReservationArgs,
        )
        self.assertFalse(is_valid)
        self.assertIn("station_id is required", err_msg)

    def test_media_conditional_payloads(self):
        schema = {"function": {"parameters": {}}}
        cases = [
            ({"command": "play"}, "target is required"),
            ({"command": "search"}, "target is required"),
            ({"command": "tune"}, "target is required"),
            ({"command": "seek"}, "value is required"),
        ]
        for args, expected_error in cases:
            with self.subTest(args=args):
                is_valid, err_msg, cleaned = validate_arguments(schema, args, MediaControlArgs)
                self.assertFalse(is_valid)
                self.assertIn(expected_error, err_msg)

        is_valid, err_msg, cleaned = validate_arguments(
            schema,
            {"command": "pause"},
            MediaControlArgs,
        )
        self.assertTrue(is_valid)

    def test_vehicle_domain_payloads(self):
        schema = {"function": {"parameters": {}}}
        is_valid, err_msg, cleaned = validate_arguments(
            schema,
            {"device": "fan", "value": "0"},
            ClimateControlArgs,
        )
        self.assertTrue(is_valid)
        self.assertIsNone(err_msg)

        invalid_cases = [
            (ClimateControlArgs, {"device": "temperature", "value": "24"}, "Input should be"),
            (ClimateControlArgs, {"device": "temp", "value": "40"}, "temperature must be between"),
            (SeatControlArgs, {"device": "seat_heat", "value": "10"}, "seat level must be between"),
        ]
        for model, args, expected_error in invalid_cases:
            with self.subTest(model=model.__name__, args=args):
                is_valid, err_msg, cleaned = validate_arguments(schema, args, model)
                self.assertFalse(is_valid)
                self.assertIn(expected_error, err_msg)

    def test_navigation_conditional_payloads(self):
        schema = {"function": {"parameters": {}}}
        invalid_cases = [
            (TrafficMonitorArgs, {"lat": 21.0}, "provide location_query or both lat and lng"),
            (MapViewArgs, {"action": "set_view"}, "view is required"),
            (MapViewArgs, {"action": "set_theme"}, "theme is required"),
            (SavedLocationsArgs, {"action": "delete"}, "label is required"),
            (SavedLocationsArgs, {"action": "save", "label": "home"}, "address or both lat and lng are required"),
        ]
        for model, args, expected_error in invalid_cases:
            with self.subTest(model=model.__name__, args=args):
                is_valid, err_msg, cleaned = validate_arguments(schema, args, model)
                self.assertFalse(is_valid)
                self.assertIn(expected_error, err_msg)

    def test_safety_and_information_conditional_payloads(self):
        schema = {"function": {"parameters": {}}}
        invalid_cases = [
            (ValetGuardianArgs, {"action": "activate"}, "pin is required"),
            (WeatherAssistantArgs, {"lat": 21.0}, "provide both lat and lon"),
        ]
        for model, args, expected_error in invalid_cases:
            with self.subTest(model=model.__name__, args=args):
                is_valid, err_msg, cleaned = validate_arguments(schema, args, model)
                self.assertFalse(is_valid)
                self.assertIn(expected_error, err_msg)

if __name__ == "__main__":
    unittest.main()
