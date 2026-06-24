from src.tools.registry import register_tool

# 1. Schema for vehicle_control
VEHICLE_CONTROL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "vehicle_control",
        "description": "Control vehicle systems including climate (ac, temperature, fan speed, defrost), seats (heating, cooling, massage), body controls (windows, sunroof, locks, trunk, mirror folding), lights (ambient color, cabin light, headlights), drive modes, and screen brightness.",
        "parameters": {
            "type": "object",
            "properties": {
                "system": {
                    "type": "string",
                    "enum": ["climate", "seat", "body", "lights", "drive", "display"],
                    "description": "Target system to adjust."
                },
                "device": {
                    "type": "string",
                    "description": "Target device component (e.g., 'ac', 'temp', 'fan', 'seat_cool', 'seat_heat', 'massage', 'window', 'sunroof', 'lock', 'trunk', 'ambient', 'headlight', 'brightness', 'drive_mode')."
                },
                "value": {
                    "type": "string",
                    "description": "Value to set. 'true'/'false' for toggles, numeric levels as strings (e.g. '24', '3', '75'), modes or colors (e.g. 'sport', 'eco', 'red', 'blue', 'open', 'close')."
                },
                "position": {
                    "type": "string",
                    "enum": ["driver", "passenger", "front", "rear", "rear_left", "rear_right", "all"],
                    "description": "Target seat/zone position (optional, default is 'all')."
                }
            },
            "required": ["system", "device", "value"]
        }
    }
}

# 2. Schema for multimedia_control
MULTIMEDIA_CONTROL_SCHEMA = {
    "type": "function",
    "function": {
        "name": "multimedia_control",
        "description": "Control music and media playback: play, pause, stop, next, prev, seek, tune radio frequency, and search playlist content.",
        "parameters": {
            "type": "object",
            "properties": {
                "command": {
                    "type": "string",
                    "enum": ["play", "pause", "stop", "next", "prev", "seek", "tune", "search"],
                    "description": "Playback command to issue."
                },
                "target": {
                    "type": "string",
                    "description": "Song name, artist name, playlist name, or radio frequency (e.g., '99.9 MHz')."
                },
                "media_type": {
                    "type": "string",
                    "enum": ["music", "radio", "podcast", "audiobook"],
                    "description": "Optional type of media source."
                },
                "value": {
                    "type": "integer",
                    "description": "Optional numerical value (e.g., seconds to seek, frequency integer)."
                }
            },
            "required": ["command"]
        }
    }
}


@register_tool(VEHICLE_CONTROL_SCHEMA)
def vehicle_control(system: str, device: str, value: str, position: str = "all") -> dict:
    """
    Mock implementation of vehicle control system.
    """
    # Validation checks for logical constraints inside mock
    if system == "climate":
        if device == "temp":
            temp_val = float(value)
            if not (16.0 <= temp_val <= 32.0):
                raise ValueError(f"Temperature {temp_val} must be between 16.0°C and 32.0°C.")
        elif device == "fan":
            fan_val = int(value)
            if not (1 <= fan_val <= 8):
                raise ValueError(f"Fan speed {fan_val} must be between 1 and 8.")
                
    elif system == "seat":
        if device in ["seat_cool", "seat_heat", "massage"]:
            level = int(value)
            if not (0 <= level <= 3):
                raise ValueError(f"Seat level {level} must be between 0 (off) and 3 (high).")

    return {
        "status": "success",
        "system": system,
        "device": device,
        "position": position,
        "set_value": value,
        "message": f"Successfully set {system} {device} to '{value}' at zone '{position}'."
    }

@register_tool(MULTIMEDIA_CONTROL_SCHEMA)
def multimedia_control(command: str, target: str = None, media_type: str = "music", value: int = None) -> dict:
    """
    Mock implementation of media controls.
    """
    playback_desc = f"issued '{command}' command"
    if target:
        playback_desc += f" for target '{target}'"
    if media_type:
        playback_desc += f" ({media_type})"
    if value is not None:
        playback_desc += f" with value {value}"

    return {
        "status": "success",
        "command": command,
        "media_type": media_type,
        "target": target,
        "value": value,
        "message": f"Media system successfully {playback_desc}."
    }
