from typing import Literal, Optional, Type

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ToolArguments(BaseModel):
    """Strict base model used by all built-in car tools."""

    model_config = ConfigDict(extra="forbid")


class VehicleControlArgs(ToolArguments):
    system: Literal["climate", "seat", "body", "lights", "drive", "display"]
    device: str = Field(description="Target component. Climate devices include temp and fan.")
    value: str = Field(
        description="Value to apply. For climate temp use Celsius. For climate fan use integer 1-8; low=2, medium=4, high=7."
    )
    position: Literal["driver", "passenger", "front", "rear", "rear_left", "rear_right", "all"] = "all"

    @model_validator(mode="after")
    def validate_vehicle_value(self):
        if self.system == "climate" and self.device == "temp":
            temperature = float(self.value)
            if not 16.0 <= temperature <= 32.0:
                raise ValueError("temperature must be between 16 and 32 degrees Celsius")
        if self.system == "climate" and self.device == "fan":
            fan_speed = int(self.value)
            if not 1 <= fan_speed <= 8:
                raise ValueError("fan speed must be between 1 and 8")
        if self.system == "seat" and self.device in {"seat_cool", "seat_heat", "massage"}:
            seat_level = int(self.value)
            if not 0 <= seat_level <= 3:
                raise ValueError("seat level must be between 0 and 3")
        return self


class MultimediaControlArgs(ToolArguments):
    command: Literal["play", "pause", "stop", "next", "prev", "seek", "tune", "search"]
    target: Optional[str] = None
    media_type: Literal["music", "radio", "podcast", "audiobook"] = "music"
    value: Optional[int] = None

    @model_validator(mode="after")
    def require_command_payload(self):
        if self.command in {"play", "search", "tune"} and not self.target:
            raise ValueError(f"target is required for {self.command}")
        if self.command == "seek" and self.value is None:
            raise ValueError("value is required for seek")
        return self


class RoutePlannerArgs(ToolArguments):
    dest_lat: float = Field(ge=-90, le=90)
    dest_lng: float = Field(ge=-180, le=180)
    dest_name: str = "Destination"
    avoid: str = ""
    routing_mode: Literal["fast", "short", "eco"] = "fast"


class PoiSearcherArgs(ToolArguments):
    query: str = Field(min_length=1)
    category: Optional[Literal["gas_station", "charging_station", "restaurant", "parking", "hospital", "cafe"]] = None
    lat: float = Field(default=21.0285, ge=-90, le=90)
    lng: float = Field(default=105.8542, ge=-180, le=180)
    radius: float = Field(default=2000.0, gt=0, le=50000)
    route_id: Optional[str] = None


class TrafficMonitorArgs(ToolArguments):
    location_query: Optional[str] = None
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def require_location(self):
        if not self.location_query and (self.lat is None or self.lng is None):
            raise ValueError("provide location_query or both lat and lng")
        return self


class MapViewArgs(ToolArguments):
    action: Literal["set_view", "set_theme", "start_navigation", "stop_navigation"]
    view: Optional[Literal["2d", "3d"]] = None
    theme: Optional[Literal["default", "satellite"]] = None

    @model_validator(mode="after")
    def require_action_value(self):
        if self.action == "set_view" and self.view is None:
            raise ValueError("view is required for set_view")
        if self.action == "set_theme" and self.theme is None:
            raise ValueError("theme is required for set_theme")
        return self


class SavedLocationsArgs(ToolArguments):
    action: Literal["save", "list", "delete"]
    label: Optional[str] = None
    address: Optional[str] = None
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lng: Optional[float] = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def require_location_fields(self):
        if self.action == "delete" and not self.label:
            raise ValueError("label is required for delete")
        if self.action == "save":
            if not self.label:
                raise ValueError("label is required for save")
            if not self.address and (self.lat is None or self.lng is None):
                raise ValueError("address or both lat and lng are required for save")
        return self


class WeatherAssistantArgs(ToolArguments):
    location: str = "Hanoi"
    date: str = "today"
    lat: Optional[float] = Field(default=None, ge=-90, le=90)
    lon: Optional[float] = Field(default=None, ge=-180, le=180)

    @model_validator(mode="after")
    def require_complete_coordinates(self):
        if (self.lat is None) != (self.lon is None):
            raise ValueError("provide both lat and lon")
        return self


class WebSearchArgs(ToolArguments):
    query: str = Field(min_length=1)
    category: Literal["news", "general", "sports", "lifestyle", "finance"] = "general"
    recency_filter: Literal["day", "week", "month", "year"] = "week"


class VehicleTroubleshooterArgs(ToolArguments):
    query: str = Field(min_length=1)
    affected_area: Optional[Literal["battery", "tires", "infotainment", "climate", "brakes", "adas", "motor"]] = None
    error_code: Optional[str] = None


class ChargingReservationArgs(ToolArguments):
    action: Literal["search", "check_status", "reserve", "cancel"]
    station_id: Optional[str] = None
    connector_type: Literal["CCS2", "CHAdeMO", "Type2", "Supercharger"] = "CCS2"
    reservation_time: str = "now"
    duration_min: int = Field(default=60, ge=15, le=180)

    @model_validator(mode="after")
    def require_station(self):
        if self.action in {"check_status", "reserve", "cancel"} and not self.station_id:
            raise ValueError(f"station_id is required for {self.action}")
        return self


class ValetGuardianArgs(ToolArguments):
    action: Literal["activate", "deactivate", "status"]
    pin: Optional[str] = Field(default=None, pattern=r"^[0-9]{4}$")
    speed_limit_kph: int = Field(default=50, ge=20, le=80)
    geofence_radius_meters: int = Field(default=1000, ge=100, le=5000)

    @model_validator(mode="after")
    def require_pin_for_mutation(self):
        if self.action in {"activate", "deactivate"} and not self.pin:
            raise ValueError(f"pin is required for {self.action}")
        return self


class EmergencySosArgs(ToolArguments):
    severity: Literal["low", "medium", "critical"]
    share_medical_info: bool = False


def build_tool_schema(name: str, description: str, schema_model: Type[BaseModel]) -> dict:
    """Build an OpenAI-compatible function schema from a strict Pydantic model."""

    return {
        "type": "function",
        "function": {
            "name": name,
            "description": description,
            "parameters": schema_model.model_json_schema(),
        },
    }
