import random
from datetime import datetime
from src.tools.registry import register_tool
from src.tools.models import (
    ChargingReservationArgs,
    EmergencySosArgs,
    ValetGuardianArgs,
    build_tool_schema,
)
from src.state.vehicle_state_store import vehicle_state_store
from src.utils.mock_loader import load_mock_data

CHARGING_RESERVATION_SCHEMA = build_tool_schema(
    "charging_reservation_system",
    "Search charging stations, check connector availability, reserve a charging slot, or cancel a charging reservation.",
    ChargingReservationArgs,
)
VALET_GUARDIAN_SCHEMA = build_tool_schema(
    "valet_guardian",
    "Check, activate, or deactivate valet protection mode with PIN-based authorization for state-changing actions.",
    ValetGuardianArgs,
)
EMERGENCY_SOS_SCHEMA = build_tool_schema(
    "emergency_sos_trigger",
    "Trigger an emergency SOS alert with vehicle location, severity, optional medical info sharing, and contact notification.",
    EmergencySosArgs,
)

# Implementations
@register_tool(
    CHARGING_RESERVATION_SCHEMA,
    schema_model=ChargingReservationArgs,
    read_only=False,
    concurrency_key="charging",
    confirmation_policy=lambda args: args.get("action") in {"reserve", "cancel"},
    state_change_policy=lambda args: args.get("action") in {"reserve", "cancel"},
)
def charging_reservation_system(action: str, station_id: str = None, connector_type: str = "CCS2", reservation_time: str = "now", duration_min: int = 60) -> dict:
    if action == "search":
        stations = load_mock_data("vehicle", "charging_stations.jsonl")
        return {
            "status": "success",
            "stations": stations if stations else []
        }
        
    # Action requires station_id
    if not station_id:
        return {"status": "error", "message": "Missing station_id for charging action."}
        
    if action == "check_status":
        return {
            "status": "success",
            "station_id": station_id,
            "connector_type": connector_type,
            "vacant_slots": random.randint(0, 5),
            "total_slots": 8,
            "wait_time_min": 0 if random.choice([True, False]) else 15
        }
    elif action == "reserve":
        res_id = f"res-{random.randint(100000, 999999)}"
        slot_num = random.randint(1, 8)
        cost_est = f"{duration_min * 2500} VND"
        return {
            "status": "success",
            "action": "reserve",
            "reservation_id": res_id,
            "station_id": station_id,
            "connector_type": connector_type,
            "slot_number": slot_num,
            "time": datetime.now().isoformat() if reservation_time == "now" else reservation_time,
            "duration_minutes": duration_min,
            "estimated_cost": cost_est,
            "message": f"Successfully reserved Slot #{slot_num} ({connector_type}) at station '{station_id}' for {duration_min} mins."
        }
    else: # cancel
        return {
            "status": "success",
            "action": "cancel",
            "station_id": station_id,
            "message": f"Reservation at station '{station_id}' has been cancelled."
        }

@register_tool(
    VALET_GUARDIAN_SCHEMA,
    schema_model=ValetGuardianArgs,
    read_only=False,
    concurrency_key="safety",
    confirmation_policy=lambda args: args.get("action") in {"activate", "deactivate"},
    state_change_policy=lambda args: args.get("action") in {"activate", "deactivate"},
)
def valet_guardian(action: str, pin: str = None, speed_limit_kph: int = 50, geofence_radius_meters: int = 1000) -> dict:
    # PIN validation logic
    if action in {"activate", "deactivate"} and (not pin or not pin.isdigit() or len(pin) != 4):
         return {"status": "error", "message": "Security PIN must be exactly 4 digits."}
         
    if action == "activate":
        state_update = vehicle_state_store.apply_tool_update(
            "valet_guardian",
            {"action": action},
        )
        return {
            "status": "success",
            "valet_mode": "ACTIVE",
            "speed_limit_enforced": f"{speed_limit_kph} km/h",
            "geofence_boundary_meters": geofence_radius_meters,
            "screen_lock": "ENABLED",
            "glovebox_lock": "LOCKED",
            **state_update,
            "message": f"Valet Mode ACTIVATED. Speed capped at {speed_limit_kph}km/h, Geofence radius {geofence_radius_meters}m."
        }
    elif action == "deactivate":
        state_update = vehicle_state_store.apply_tool_update(
            "valet_guardian",
            {"action": action},
        )
        return {
            "status": "success",
            "valet_mode": "INACTIVE",
            **state_update,
            "message": "Valet Mode DEACTIVATED successfully. Glove box unlocked, screen restrictions lifted."
        }
    else:
        return {
            "status": "success",
            "valet_mode": "ACTIVE" if random.choice([True, False]) else "INACTIVE"
        }

@register_tool(
    EMERGENCY_SOS_SCHEMA,
    schema_model=EmergencySosArgs,
    read_only=False,
    concurrency_key="safety",
    confirmation_policy=lambda args: True,
    state_change_policy=lambda args: True,
)
def emergency_sos_trigger(severity: str, share_medical_info: bool = False) -> dict:
    gps_lat, gps_lng = 21.0285, 105.8542 # Simulated Hanoi coordinates
    dispatch_ambulance = (severity == "critical")
    medical_data = "Submitted (O+ blood type, No allergies)" if share_medical_info else "Withheld"
    
    # Load contacts
    contacts = load_mock_data("vehicle", "emergency_contacts.jsonl")
    contact_names = [c.get("name") for c in contacts] if contacts else ["Emergency Contact #1", "Emergency Contact #2"]
    
    return {
        "status": "success",
        "severity": severity,
        "gps_coordinates": {"lat": gps_lat, "lng": gps_lng},
        "ambulance_dispatched": dispatch_ambulance,
        "medical_data_sent": medical_data,
        "notification_list": contact_names,
        "message": f"SOS broadcasted at {severity.upper()} level. GPS coordinates pushed. Rescue dispatched: {dispatch_ambulance}."
    }
