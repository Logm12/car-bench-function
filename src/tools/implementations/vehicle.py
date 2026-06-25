from src.tools.registry import register_tool
from src.tools.models import (
    BatterySocArgs,
    BodyControlArgs,
    ClimateControlArgs,
    ComfortControlArgs,
    DisplayControlArgs,
    DriveSystemArgs,
    LightControlArgs,
    MediaControlArgs,
    SeatControlArgs,
    build_tool_schema,
)
from src.state.vehicle_state_store import vehicle_state_store
from src.utils.mock_loader import load_mock_data


BATTERY_SOC_SCHEMA = build_tool_schema(
    "battery_soc",
    "Read the selected vehicle's current battery state of charge and estimated driving range.",
    BatterySocArgs,
)

CLIMATE_CONTROL_SCHEMA = build_tool_schema(
    "climate_control",
    "Control cabin climate settings: AC power, temperature, fan speed, defrost, fan direction, recirculation, or steering wheel heat.",
    ClimateControlArgs,
)

SEAT_CONTROL_SCHEMA = build_tool_schema(
    "seat_control",
    "Control seat heating, cooling, and massage.",
    SeatControlArgs,
)

BODY_CONTROL_SCHEMA = build_tool_schema(
    "body_control",
    "Control body hardware: windows, sunroof, sunroof shade, mirrors, door locks, trunk, or charge port.",
    BodyControlArgs,
)

LIGHT_CONTROL_SCHEMA = build_tool_schema(
    "light_control",
    "Control ambient light, cabin light, headlights, and fog lights.",
    LightControlArgs,
)

DISPLAY_CONTROL_SCHEMA = build_tool_schema(
    "display_control",
    "Control in-car display brightness only.",
    DisplayControlArgs,
)

DRIVE_SYSTEM_SCHEMA = build_tool_schema(
    "drive_system",
    "Control driving configuration: drive mode, regenerative braking level, or ADAS setting.",
    DriveSystemArgs,
)

COMFORT_CONTROL_SCHEMA = build_tool_schema(
    "comfort_control",
    "Control non-climate comfort features: perfume diffuser intensity or cabin privacy mode.",
    ComfortControlArgs,
)

MEDIA_CONTROL_SCHEMA = build_tool_schema(
    "media_control",
    "Control media playback for music, radio, podcasts, and audiobooks: play, pause, stop, skip, search, seek, tune, source, shuffle, repeat, browse, or list playlists.",
    MediaControlArgs,
)


def _control_result(system: str, device: str, value: str, position: str = None, **extra) -> dict:
    result = {
        "status": "success",
        "system": system,
        "device": device,
        "set_value": value,
        "message": f"Successfully set {system} {device} to '{value}'.",
    }
    if position is not None:
        result["position"] = position
        result["message"] = f"Successfully set {system} {device} to '{value}' at zone '{position}'."
    result.update(extra)
    return result


def _stateful_control_result(tool_name: str, system: str, device: str, value: str, position: str = None, **extra) -> dict:
    state_update = vehicle_state_store.apply_tool_update(
        tool_name,
        {"device": device, "value": value, "position": position},
    )
    return _control_result(system, device, value, position, **extra, **state_update)


@register_tool(
    BATTERY_SOC_SCHEMA,
    schema_model=BatterySocArgs,
    read_only=True,
    concurrency_key="vehicle",
)
def battery_soc(state_id: str = None) -> dict:
    selected = vehicle_state_store.get_state(state_id)
    if not selected:
        return {"status": "error", "message": "Vehicle state fixture not found."}
    if state_id and selected.get("state_id") != state_id:
        return {"status": "error", "message": f"Vehicle state '{state_id}' not found."}

    return {
        "status": "success",
        "state_id": selected.get("state_id"),
        "battery_soc": selected.get("battery_soc"),
        "range_km": selected.get("range_km"),
        "vehicle_state": selected,
        "message": f"Battery SOC is {selected.get('battery_soc')}% with estimated range {selected.get('range_km')} km.",
    }


@register_tool(
    CLIMATE_CONTROL_SCHEMA,
    schema_model=ClimateControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
def climate_control(device: str, value: str, position: str = "all", unit: str = "C") -> dict:
    return _stateful_control_result("climate_control", "climate", device, value, position, unit=unit)


@register_tool(
    SEAT_CONTROL_SCHEMA,
    schema_model=SeatControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
def seat_control(device: str, value: str, position: str = "driver") -> dict:
    return _stateful_control_result("seat_control", "seat", device, value, position)


@register_tool(
    BODY_CONTROL_SCHEMA,
    schema_model=BodyControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
def body_control(device: str, value: str, position: str = "all") -> dict:
    return _stateful_control_result("body_control", "body", device, value, position)


@register_tool(
    LIGHT_CONTROL_SCHEMA,
    schema_model=LightControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
def light_control(device: str, value: str, position: str = "all") -> dict:
    return _stateful_control_result("light_control", "lights", device, value, position)


@register_tool(
    DISPLAY_CONTROL_SCHEMA,
    schema_model=DisplayControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
def display_control(device: str, value: str) -> dict:
    return _stateful_control_result("display_control", "display", device, value)


@register_tool(
    DRIVE_SYSTEM_SCHEMA,
    schema_model=DriveSystemArgs,
    read_only=False,
    concurrency_key="vehicle",
    confirmation_policy=lambda args: args.get("device") == "adas_settings",
    state_change_policy=lambda args: True,
)
def drive_system(device: str, value: str) -> dict:
    return _stateful_control_result("drive_system", "drive", device, value)


@register_tool(
    COMFORT_CONTROL_SCHEMA,
    schema_model=ComfortControlArgs,
    read_only=False,
    concurrency_key="vehicle",
)
def comfort_control(device: str, value: str) -> dict:
    return _stateful_control_result("comfort_control", "comfort", device, value)


@register_tool(
    MEDIA_CONTROL_SCHEMA,
    schema_model=MediaControlArgs,
    read_only=False,
    concurrency_key="media",
)
def media_control(command: str, target: str = None, media_type: str = "music", value: int = None) -> dict:
    playback_desc = f"issued '{command}' command"
    if target:
        media_items = [
            item
            for item in load_mock_data("multimedia", "music.jsonl")
            if item.get("media_type", "music") == media_type
        ]
        mock_music = next((item for item in media_items if target.lower() in item.get("title", "").lower()), None)
        if not mock_music:
            mock_music = next((item for item in media_items if target.lower() in item.get("artist", "").lower()), None)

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
        "message": f"Media system successfully {playback_desc}.",
    }
