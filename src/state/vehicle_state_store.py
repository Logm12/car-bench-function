from __future__ import annotations

from contextvars import ContextVar
from copy import deepcopy
from threading import RLock
from typing import Any, Dict, List, Optional

from src.utils.mock_loader import load_mock_data


_current_vehicle_state_id: ContextVar[Optional[str]] = ContextVar(
    "current_vehicle_state_id",
    default=None,
)


def set_current_vehicle_state_id(state_id: Optional[str]):
    return _current_vehicle_state_id.set(state_id)


def reset_current_vehicle_state_id(token) -> None:
    _current_vehicle_state_id.reset(token)


def get_current_vehicle_state_id() -> Optional[str]:
    return _current_vehicle_state_id.get()


def _deep_merge(base: Dict[str, Any], patch: Dict[str, Any]) -> Dict[str, Any]:
    for key, value in patch.items():
        if isinstance(value, dict) and isinstance(base.get(key), dict):
            _deep_merge(base[key], value)
        else:
            base[key] = value
    return base


def _to_bool(value: Any) -> bool:
    if isinstance(value, bool):
        return value
    return str(value).strip().lower() in {"1", "true", "on", "yes", "open", "active", "enabled", "locked"}


def _to_int(value: Any, fallback: int = 0) -> int:
    try:
        return int(float(value))
    except (TypeError, ValueError):
        return fallback


def _normalize_open_closed(value: Any) -> str:
    text = str(value).strip().lower()
    if text in {"open", "on", "true", "1", "unlocked"}:
        return "open"
    return "closed"


def _normalize_folded(value: Any) -> str:
    text = str(value).strip().lower()
    if text in {"fold", "folded", "close", "closed", "on", "true", "1"}:
        return "folded"
    return "unfolded"


def _positions(position: Optional[str], all_positions: List[str]) -> List[str]:
    if not position or position in {"all", "front", "rear"}:
        if position == "front":
            return [item for item in all_positions if item in {"driver", "passenger"}]
        if position == "rear":
            return [item for item in all_positions if item in {"rear_left", "rear_right"}]
        return list(all_positions)
    return [position] if position in all_positions else []


class VehicleStateStore:
    """In-memory runtime state seeded from tests/fixtures mock data."""

    def __init__(self) -> None:
        self._lock = RLock()
        self._states: Dict[str, Dict[str, Any]] = {}
        self._load()

    def _load(self) -> None:
        states = load_mock_data("vehicle", "vehicle_state.jsonl")
        self._states = {
            state["state_id"]: deepcopy(state)
            for state in states
            if state.get("state_id")
        }

    def reset(self) -> None:
        with self._lock:
            self._load()

    def list_states(self) -> List[Dict[str, Any]]:
        with self._lock:
            return [deepcopy(state) for state in self._states.values()]

    def get_state(self, state_id: Optional[str] = None) -> Optional[Dict[str, Any]]:
        with self._lock:
            resolved_id = state_id or get_current_vehicle_state_id()
            if resolved_id in self._states:
                return deepcopy(self._states[resolved_id])
            if self._states:
                return deepcopy(next(iter(self._states.values())))
            return None

    def apply_delta(self, state_id: Optional[str], delta: Dict[str, Any]) -> Optional[Dict[str, Any]]:
        with self._lock:
            resolved_id = state_id or get_current_vehicle_state_id()
            if resolved_id not in self._states:
                if not self._states:
                    return None
                resolved_id = next(iter(self._states))
            _deep_merge(self._states[resolved_id], deepcopy(delta))
            return deepcopy(self._states[resolved_id])

    def apply_tool_update(self, tool_name: str, args: Dict[str, Any], state_id: Optional[str] = None) -> Dict[str, Any]:
        delta = build_vehicle_state_delta(tool_name, args)
        if not delta:
            state = self.get_state(state_id)
            return {"state_delta": {}, "vehicle_state": state}
        state = self.apply_delta(state_id, delta)
        return {"state_delta": delta, "vehicle_state": state}


def build_vehicle_state_delta(tool_name: str, args: Dict[str, Any]) -> Dict[str, Any]:
    device = args.get("device")
    value = args.get("value")
    position = args.get("position", "all")

    if tool_name == "climate_control":
        if device == "temp":
            updates = {}
            for zone in _positions(position, ["driver", "passenger"]):
                updates[f"temp_{zone}"] = _to_int(value, 22)
            return {"climate": updates}
        if device == "fan":
            return {"climate": {"fan_speed": _to_int(value, 0)}}
        if device == "ac":
            return {"climate": {"ac_on": _to_bool(value)}}
        if device in {"defrost", "recirculation", "steering_heat"}:
            return {"climate": {device: _to_bool(value)}}
        if device == "fan_direction":
            return {"climate": {"fan_direction": str(value)}}

    if tool_name == "seat_control":
        updates = {}
        for zone in _positions(position, ["driver", "passenger", "rear_left", "rear_right"]):
            updates.setdefault(zone, {})[device] = _to_int(value, 0)
        return {"seats": updates}

    if tool_name == "body_control":
        if device == "window":
            updates = {}
            for zone in _positions(position, ["driver", "passenger", "rear_left", "rear_right"]):
                updates[zone] = _to_int(value, 0)
            return {"windows": updates}
        if device == "sunroof_shade":
            return {"windows": {"sunroof_shade": _to_int(value, 0)}}
        if device == "sunroof":
            return {"body": {"sunroof": _to_int(value, 0)}}
        if device == "mirror":
            mirrors = {}
            mirror_positions = {"driver": "left", "passenger": "right", "left": "left", "right": "right"}
            target = mirror_positions.get(position)
            for side in ([target] if target else ["left", "right"]):
                mirrors[side] = _normalize_folded(value)
            return {"body": {"mirrors": mirrors}}
        if device == "lock":
            return {"doors": {"locked": _to_bool(value)}}
        if device in {"trunk", "charge_port"}:
            return {"body": {device: _normalize_open_closed(value)}}

    if tool_name == "light_control":
        return {"lights": {device: str(value)}}

    if tool_name == "display_control":
        if device == "brightness":
            return {"display": {"brightness": _to_int(value, 70)}}

    if tool_name == "drive_system":
        return {"drive": {device: str(value)}}

    if tool_name == "comfort_control":
        if device == "privacy_mode":
            return {"comfort": {"privacy_mode": _to_bool(value)}}
        return {"comfort": {device: str(value)}}

    if tool_name == "valet_guardian":
        action = args.get("action")
        if action == "activate":
            return {"comfort": {"privacy_mode": True}}
        if action == "deactivate":
            return {"comfort": {"privacy_mode": False}}

    return {}


vehicle_state_store = VehicleStateStore()
