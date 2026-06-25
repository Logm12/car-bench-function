import json
from pathlib import Path


MOCK_DATA_DIR = Path("tests/fixtures/mock_data")


def load_jsonl(path):
    rows = []
    for line_no, line in enumerate(path.read_text(encoding="utf-8").splitlines(), start=1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            raise AssertionError(f"{path}:{line_no} is not valid JSON: {exc}") from exc
    return rows


def test_all_mock_jsonl_files_parse():
    files = sorted(MOCK_DATA_DIR.rglob("*.jsonl"))
    assert files
    for path in files:
        assert load_jsonl(path), f"{path} has no records"


def test_weather_mock_format_matches_tool_output_contract():
    for row in load_jsonl(MOCK_DATA_DIR / "information/weather.jsonl"):
        assert {"city", "temperature_c", "condition", "humidity_pct", "forecast", "aqi", "uv_index"} <= set(row)
        assert isinstance(row["city"], str) and row["city"]
        assert 0 <= row["humidity_pct"] <= 100
        assert 0 <= row["uv_index"] <= 12
        assert 0 <= row["aqi"] <= 500


def test_poi_mock_format_matches_navigation_tool_categories():
    categories = {
        "restaurant",
        "cafe",
        "supermarket",
        "gas_station",
        "hospital",
        "shopping_mall",
        "charging_station",
        "hotel",
        "pharmacy",
    }
    for row in load_jsonl(MOCK_DATA_DIR / "navigation/pois.jsonl"):
        assert {"id", "category", "name", "city", "rating"} <= set(row)
        assert row["category"] in categories
        assert row["category"] != "ev_charging_station"
        assert 0 <= row["rating"] <= 5


def test_saved_places_mock_has_label_alias_for_tool_schema():
    for row in load_jsonl(MOCK_DATA_DIR / "navigation/saved_places.jsonl"):
        assert {"id", "name", "label", "address", "type"} <= set(row)
        assert row["label"] == row["name"]
        assert row["type"] in {"home", "work", "other"}


def test_charging_station_mock_has_connector_fields():
    for row in load_jsonl(MOCK_DATA_DIR / "vehicle/charging_stations.jsonl"):
        assert {
            "station_id",
            "name",
            "address",
            "total_slots",
            "fast_charging",
            "connector_type",
            "vacant_slots",
            "CCS2_available",
        } <= set(row)
        assert row["connector_type"] in {"CCS2", "CHAdeMO", "Type2", "Supercharger"}
        assert 0 <= row["vacant_slots"] <= row["total_slots"]
        assert 0 <= row["CCS2_available"] <= row["total_slots"]


def test_music_mock_matches_media_control_schema():
    rows = load_jsonl(MOCK_DATA_DIR / "multimedia/music.jsonl")
    ids = [row["id"] for row in rows]
    assert len(ids) == len(set(ids))
    for row in rows:
        assert {"id", "title", "artist", "genre", "media_type"} <= set(row)
        assert row["media_type"] in {"music", "radio", "podcast", "audiobook"}
        assert row["media_type"] != "playlist"
        assert row["title"]
        assert row["artist"]


def test_vehicle_state_mock_matches_runtime_store_shape():
    for row in load_jsonl(MOCK_DATA_DIR / "vehicle/vehicle_state.jsonl"):
        assert {
            "state_id",
            "battery_soc",
            "range_km",
            "climate",
            "windows",
            "doors",
            "body",
            "seats",
            "lights",
            "display",
            "drive",
            "comfort",
        } <= set(row)
        assert row["state_id"].startswith("driver_vs_")
        assert 0 <= row["battery_soc"] <= 100
        assert 0 <= row["climate"]["fan_speed"] <= 8
        assert "sunroof_shade" in row["windows"]
        assert "sunshade" not in row["windows"]
