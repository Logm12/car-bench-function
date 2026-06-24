import random
from datetime import datetime
from src.tools.registry import register_tool

# Schemas (aligned with Week 2 documentation design)
CHARGING_RESERVATION_SCHEMA = {
    "type": "function",
    "function": {
        "name": "charging_reservation_system",
        "description": "Find EV charging stations, check real-time vacant connectors, and book/reserve a charging slot.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["search", "check_status", "reserve", "cancel"],
                    "description": "Action to perform."
                },
                "station_id": {
                    "type": "string",
                    "description": "Unique charging station ID (required for check_status and reserve)."
                },
                "connector_type": {
                    "type": "string",
                    "enum": ["CCS2", "CHAdeMO", "Type2", "Supercharger"],
                    "description": "Required connector slot standard."
                },
                "reservation_time": {
                    "type": "string",
                    "description": "Desired ISO-8601 reservation timestamp or 'now'."
                },
                "duration_min": {
                    "type": "integer",
                    "minimum": 15,
                    "maximum": 180,
                    "description": "Estimated reservation charging time (15 to 180 mins)."
                }
            },
            "required": ["action"]
        }
    }
}

SMART_HOME_GATEWAY_SCHEMA = {
    "type": "function",
    "function": {
        "name": "smart_home_gateway",
        "description": "Control linked home automation devices (garage door, house lights, home air conditioner, home alarm system) from the car.",
        "parameters": {
            "type": "object",
            "properties": {
                "device": {
                    "type": "string",
                    "enum": ["garage_door", "home_ac", "home_light", "security_system"],
                    "description": "Target smart home IoT device."
                },
                "action": {
                    "type": "string",
                    "enum": ["open", "close", "turn_on", "turn_off", "set_value"],
                    "description": "Control action."
                },
                "value": {
                    "type": "string",
                    "description": "Value to set (e.g. target climate temperature like '24.5', or intensity '70')."
                }
            },
            "required": ["device", "action"]
        }
    }
}

VALET_GUARDIAN_SCHEMA = {
    "type": "function",
    "function": {
        "name": "valet_guardian",
        "description": "Activate or deactivate Valet Mode to lock center screen data, secure glove box, enforce speed limits, and set geofence boundaries.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {
                    "type": "string",
                    "enum": ["activate", "deactivate", "status"],
                    "description": "Valet guardian target action."
                },
                "pin": {
                    "type": "string",
                    "pattern": "^[0-9]{4}$",
                    "description": "4-digit security PIN to toggle valet guardian."
                },
                "speed_limit_kph": {
                    "type": "integer",
                    "minimum": 20,
                    "maximum": 80,
                    "description": "Maximum drive velocity limit (km/h)."
                },
                "geofence_radius_meters": {
                    "type": "integer",
                    "minimum": 100,
                    "maximum": 5000,
                    "description": "Boundary radius alert from parked point (meters)."
                }
            },
            "required": ["action", "pin"]
        }
    }
}

EMERGENCY_SOS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "emergency_sos_trigger",
        "description": "Broadcast emergency alarm and vehicle GPS coordinates to road rescue services and emergency contacts.",
        "parameters": {
            "type": "object",
            "properties": {
                "severity": {
                    "type": "string",
                    "enum": ["low", "medium", "critical"],
                    "description": "Severity of incident (critical: deploy airbags/dispatch ambulance immediately)."
                },
                "share_medical_info": {
                    "type": "boolean",
                    "description": "Allow automatic push of blood type and emergency contact list to responders."
                }
            },
            "required": ["severity"]
        }
    }
}

# Implementations
@register_tool(CHARGING_RESERVATION_SCHEMA)
def charging_reservation_system(action: str, station_id: str = None, connector_type: str = "CCS2", reservation_time: str = "now", duration_min: int = 60) -> dict:
    if action == "search":
        return {
            "status": "success",
            "stations": [
                {"station_id": "station-045", "name": "VinFast Landmark 81", "CCS2_available": 3, "total_slots": 10},
                {"station_id": "station-109", "name": "VinFast Hanoi Center", "CCS2_available": 0, "total_slots": 6}
            ]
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

@register_tool(SMART_HOME_GATEWAY_SCHEMA)
def smart_home_gateway(device: str, action: str, value: str = None) -> dict:
    # Handle operations
    target_state = value or ("ON" if action in ["open", "turn_on"] else "OFF")
    
    return {
        "status": "success",
        "device": device,
        "action": action,
        "current_state": target_state,
        "message": f"Smart home device '{device}' adjusted successfully to '{target_state}'."
    }

@register_tool(VALET_GUARDIAN_SCHEMA)
def valet_guardian(action: str, pin: str, speed_limit_kph: int = 50, geofence_radius_meters: int = 1000) -> dict:
    # PIN validation logic
    if not pin.isdigit() or len(pin) != 4:
         return {"status": "error", "message": "Security PIN must be exactly 4 digits."}
         
    if action == "activate":
        return {
            "status": "success",
            "valet_mode": "ACTIVE",
            "speed_limit_enforced": f"{speed_limit_kph} km/h",
            "geofence_boundary_meters": geofence_radius_meters,
            "screen_lock": "ENABLED",
            "glovebox_lock": "LOCKED",
            "message": f"Valet Mode ACTIVATED. Speed capped at {speed_limit_kph}km/h, Geofence radius {geofence_radius_meters}m."
        }
    elif action == "deactivate":
        return {
            "status": "success",
            "valet_mode": "INACTIVE",
            "message": "Valet Mode DEACTIVATED successfully. Glove box unlocked, screen restrictions lifted."
        }
    else:
        return {
            "status": "success",
            "valet_mode": "ACTIVE" if random.choice([True, False]) else "INACTIVE"
        }

@register_tool(EMERGENCY_SOS_SCHEMA)
def emergency_sos_trigger(severity: str, share_medical_info: bool = False) -> dict:
    gps_lat, gps_lng = 21.0285, 105.8542 # Simulated Hanoi coordinates
    dispatch_ambulance = (severity == "critical")
    medical_data = "Submitted (O+ blood type, No allergies)" if share_medical_info else "Withheld"
    
    return {
        "status": "success",
        "severity": severity,
        "gps_coordinates": {"lat": gps_lat, "lng": gps_lng},
        "ambulance_dispatched": dispatch_ambulance,
        "medical_data_sent": medical_data,
        "notification_list": ["Emergency Contact #1", "Emergency Contact #2"],
        "message": f"SOS broadcasted at {severity.upper()} level. GPS coordinates pushed. Rescue dispatched: {dispatch_ambulance}."
    }
