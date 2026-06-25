from src.tools.registry import register_tool
from src.tools.models import (
    MultimediaControlArgs,
    VehicleControlArgs,
    build_tool_schema,
)
from src.utils.mock_loader import find_mock_item

VEHICLE_CONTROL_SCHEMA = build_tool_schema(
    "vehicle_control",
    "Control climate, seats, body controls, lights, drive modes, and displays.",
    VehicleControlArgs,
)

MULTIMEDIA_CONTROL_SCHEMA = build_tool_schema(
    "multimedia_control",
    "Control music, radio, podcasts, audiobooks, and media playback.",
    MultimediaControlArgs,
)


@register_tool(
    VEHICLE_CONTROL_SCHEMA,
    schema_model=VehicleControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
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

@register_tool(
    MULTIMEDIA_CONTROL_SCHEMA,
    schema_model=MultimediaControlArgs,
    read_only=False,
    concurrency_key="media",
)
def multimedia_control(command: str, target: str = None, media_type: str = "music", value: int = None) -> dict:
    """
    Mock implementation of media controls.
    """
    playback_desc = f"issued '{command}' command"
    if target:
        # Search mock data
        mock_music = find_mock_item("multimedia", "music.jsonl", title=target)
        if not mock_music:
            mock_music = find_mock_item("multimedia", "music.jsonl", artist=target)
            
        if mock_music:
            actual_target = f"{mock_music.get('title')} by {mock_music.get('artist')}"
            playback_desc += f" for target '{actual_target}'"
            target = actual_target
        else:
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
