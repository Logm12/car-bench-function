from typing import Literal, Optional, Type

from pydantic import BaseModel, ConfigDict, Field, model_validator


class ToolArguments(BaseModel):
    """Strict base model used by all built-in car tools."""

    model_config = ConfigDict(extra="forbid")


class BatterySocArgs(ToolArguments):
    state_id: Optional[str] = Field(default=None, description="Vehicle state ID, such as driver_vs_001.")


class ClimateControlArgs(ToolArguments):
    device: Literal["ac", "temp", "fan", "defrost", "fan_direction", "recirculation", "steering_heat"] = Field(
        description="Climate device to control."
    )
    value: str = Field(description="Value to set. For temp use degrees; for fan use integer 0-8.")
    position: Literal["driver", "passenger", "front", "rear", "all"] = Field(
        default="all", description="Climate zone or position."
    )
    unit: Literal["C", "F"] = Field(default="C", description="Temperature unit for temp requests.")

    @model_validator(mode="after")
    def validate_climate_value(self):
        if self.device == "temp":
            temperature = float(self.value)
            if self.unit == "C" and not 16.0 <= temperature <= 32.0:
                raise ValueError("temperature must be between 16 and 32 degrees Celsius")
            if self.unit == "F" and not 60.0 <= temperature <= 90.0:
                raise ValueError("temperature must be between 60 and 90 degrees Fahrenheit")
        if self.device == "fan":
            fan_speed = int(self.value)
            if not 0 <= fan_speed <= 8:
                raise ValueError("fan speed must be between 0 and 8")
        return self


class SeatControlArgs(ToolArguments):
    device: Literal["seat_cool", "seat_heat", "massage"] = Field(description="Seat device to control.")
    value: str = Field(description="Seat level 0-3.")
    position: Literal["driver", "passenger", "rear_left", "rear_right", "all"] = Field(
        default="driver", description="Seat position."
    )

    @model_validator(mode="after")
    def validate_seat_value(self):
        seat_level = int(self.value)
        if not 0 <= seat_level <= 3:
            raise ValueError("seat level must be between 0 and 3")
        return self


class BodyControlArgs(ToolArguments):
    device: Literal["window", "sunroof", "sunroof_shade", "mirror", "lock", "trunk", "charge_port"] = Field(
        description="Body device to control."
    )
    value: str = Field(description="Value to set, such as open, close, lock, unlock, true, false, or percentage.")
    position: Literal["driver", "passenger", "rear_left", "rear_right", "rear", "front", "all"] = Field(
        default="all", description="Body position or zone."
    )


class LightControlArgs(ToolArguments):
    device: Literal["ambient", "cabin_light", "headlight", "fog_light"] = Field(description="Light device to control.")
    value: str = Field(description="Value to set, such as on, off, brightness level, or color.")
    position: Literal["front", "rear", "all"] = Field(default="all", description="Light position.")


class DisplayControlArgs(ToolArguments):
    device: Literal["brightness"] = Field(description="Display device to control.")
    value: str = Field(description="Brightness value or mode.")


class DriveSystemArgs(ToolArguments):
    device: Literal["drive_mode", "regen_brake", "adas_settings"] = Field(description="Drive system setting.")
    value: str = Field(description="Drive mode, regen level, or ADAS setting value.")


class ComfortControlArgs(ToolArguments):
    device: Literal["perfume_diffuser", "privacy_mode"] = Field(description="Comfort feature to control.")
    value: str = Field(description="Value to set, such as on/off, mode, or intensity.")


class MediaControlArgs(ToolArguments):
    command: Literal["play", "pause", "stop", "next", "prev", "seek", "tune", "search", "source", "shuffle", "repeat", "browse", "list_playlists"] = Field(
        description="Media command to execute."
    )
    target: Optional[str] = Field(default=None, description="Song, artist, or podcast name to play/search.")
    media_type: Literal["music", "radio", "podcast", "audiobook"] = Field(
        default="music", description="Type of media to play."
    )
    value: Optional[int] = Field(default=None, description="Optional numerical value for seek/tune commands.")

    @model_validator(mode="after")
    def require_command_payload(self):
        if self.command in {"play", "search", "tune"} and not self.target:
            raise ValueError(f"target is required for {self.command}")
        if self.command == "seek" and self.value is None:
            raise ValueError("value is required for seek")
        return self


class RoutePlannerArgs(ToolArguments):
    dest_lat: float = Field(ge=-90, le=90, description="Destination latitude.")
    dest_lng: float = Field(ge=-180, le=180, description="Destination longitude.")
    dest_name: str = Field(default="Destination", description="Name of the destination.")
    avoid: str = Field(default="", description="Types of roads to avoid (e.g., tolls, highways).")
    routing_mode: Literal["fast", "short", "eco"] = Field(default="fast", description="Preferred route type.")


class PoiSearcherArgs(ToolArguments):
    query: str = Field(min_length=1, description="Search term for the point of interest.")
    category: Optional[Literal["gas_station", "charging_station", "restaurant", "parking", "hospital", "cafe"]] = Field(
        default=None, description="Specific category to filter by."
    )
    lat: float = Field(default=21.0285, ge=-90, le=90, description="Current or search center latitude.")
    lng: float = Field(default=105.8542, ge=-180, le=180, description="Current or search center longitude.")
    radius: float = Field(default=2000.0, gt=0, le=50000, description="Search radius in meters.")
    route_id: Optional[str] = Field(default=None, description="Optional route ID to search along the route.")


class TrafficMonitorArgs(ToolArguments):
    location_query: Optional[str] = Field(default=None, description="Text description of the location to check.")
    lat: Optional[float] = Field(default=None, ge=-90, le=90, description="Latitude of the location.")
    lng: Optional[float] = Field(default=None, ge=-180, le=180, description="Longitude of the location.")

    @model_validator(mode="after")
    def require_location(self):
        if not self.location_query and (self.lat is None or self.lng is None):
            raise ValueError("provide location_query or both lat and lng")
        return self


class MapViewArgs(ToolArguments):
    action: Literal["set_view", "set_theme", "start_navigation", "stop_navigation"] = Field(
        description="Map action to perform."
    )
    view: Optional[Literal["2d", "3d"]] = Field(default=None, description="2D or 3D view mode.")
    theme: Optional[Literal["default", "satellite"]] = Field(default=None, description="Map visual theme.")

    @model_validator(mode="after")
    def require_action_value(self):
        if self.action == "set_view" and self.view is None:
            raise ValueError("view is required for set_view")
        if self.action == "set_theme" and self.theme is None:
            raise ValueError("theme is required for set_theme")
        return self


class SavedLocationsArgs(ToolArguments):
    action: Literal["save", "list", "delete"] = Field(description="Action to perform on saved locations.")
    label: Optional[str] = Field(default=None, description="Name or tag for the location (e.g., Home, Work).")
    address: Optional[str] = Field(default=None, description="Physical address.")
    lat: Optional[float] = Field(default=None, ge=-90, le=90, description="Latitude.")
    lng: Optional[float] = Field(default=None, ge=-180, le=180, description="Longitude.")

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
    location: str = Field(default="Hanoi", description="City or area name.")
    date: str = Field(default="today", description="Date for the forecast (e.g., today, tomorrow).")
    lat: Optional[float] = Field(default=None, ge=-90, le=90, description="Latitude.")
    lon: Optional[float] = Field(default=None, ge=-180, le=180, description="Longitude.")

    @model_validator(mode="after")
    def require_complete_coordinates(self):
        if (self.lat is None) != (self.lon is None):
            raise ValueError("provide both lat and lon")
        return self


class WebSearchArgs(ToolArguments):
    query: str = Field(min_length=1, description="Search query.")
    category: Literal["news", "general", "sports", "lifestyle", "finance"] = Field(
        default="general", description="Search category."
    )
    recency_filter: Literal["day", "week", "month", "year"] = Field(
        default="week", description="How recent the information should be."
    )


class VehicleTroubleshooterArgs(ToolArguments):
    query: str = Field(min_length=1, description="Description of the issue or question.")
    affected_area: Optional[Literal["battery", "tires", "infotainment", "climate", "brakes", "adas", "motor"]] = Field(
        default=None, description="Specific vehicle component experiencing the issue."
    )
    error_code: Optional[str] = Field(default=None, description="Diagnostic error code (if any).")


class ChargingReservationArgs(ToolArguments):
    action: Literal["search", "check_status", "reserve", "cancel"] = Field(description="Action to perform.")
    station_id: Optional[str] = Field(default=None, description="ID of the charging station.")
    connector_type: Literal["CCS2", "CHAdeMO", "Type2", "Supercharger"] = Field(
        default="CCS2", description="Type of charging connector."
    )
    reservation_time: str = Field(default="now", description="When the reservation should start.")
    duration_min: int = Field(default=60, ge=15, le=180, description="Duration of the reservation in minutes.")

    @model_validator(mode="after")
    def require_station(self):
        if self.action in {"check_status", "reserve", "cancel"} and not self.station_id:
            raise ValueError(f"station_id is required for {self.action}")
        return self


class ValetGuardianArgs(ToolArguments):
    action: Literal["activate", "deactivate", "status"] = Field(description="Action for valet mode.")
    pin: Optional[str] = Field(default=None, pattern=r"^[0-9]{4}$", description="4-digit PIN code for authorization.")
    speed_limit_kph: int = Field(default=50, ge=20, le=80, description="Maximum allowed speed in km/h.")
    geofence_radius_meters: int = Field(default=1000, ge=100, le=5000, description="Maximum allowed distance from current location.")

    @model_validator(mode="after")
    def require_pin_for_mutation(self):
        if self.action in {"activate", "deactivate"} and not self.pin:
            raise ValueError(f"pin is required for {self.action}")
        return self


class EmergencySosArgs(ToolArguments):
    severity: Literal["low", "medium", "critical"] = Field(description="Severity level of the emergency.")
    share_medical_info: bool = Field(default=False, description="Whether to share driver's medical info with responders.")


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
