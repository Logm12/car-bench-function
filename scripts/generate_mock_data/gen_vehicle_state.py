import json
import os
from copy import deepcopy

from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()

try:
    from tqdm import tqdm
except ImportError:
    print("Please install tqdm: pip install tqdm")
    raise SystemExit(1)


FALLBACK_STATE = {
    "battery_soc": 60,
    "range_km": 240,
    "climate": {
        "ac_on": True,
        "fan_speed": 3,
        "temp_driver": 22,
        "temp_passenger": 23,
        "defrost": False,
        "fan_direction": "face",
        "recirculation": False,
        "steering_heat": False,
    },
    "windows": {
        "driver": 0,
        "passenger": 0,
        "rear_left": 0,
        "rear_right": 0,
        "sunroof_shade": 0,
    },
    "doors": {"locked": True},
    "body": {
        "sunroof": 0,
        "mirrors": {"left": "unfolded", "right": "unfolded"},
        "trunk": "closed",
        "charge_port": "closed",
    },
    "seats": {
        "driver": {"seat_heat": 0, "seat_cool": 1, "massage": 0},
        "passenger": {"seat_heat": 0, "seat_cool": 1, "massage": 0},
        "rear_left": {"seat_heat": 0, "seat_cool": 0, "massage": 0},
        "rear_right": {"seat_heat": 0, "seat_cool": 0, "massage": 0},
    },
    "lights": {
        "ambient": "blue",
        "cabin_light": "off",
        "headlight": "auto",
        "fog_light": "off",
    },
    "display": {"brightness": 70},
    "drive": {
        "drive_mode": "normal",
        "regen_brake": "medium",
        "adas_settings": "enabled",
    },
    "comfort": {"perfume_diffuser": "low", "privacy_mode": False},
}


def clamp_number(value, minimum, maximum, fallback):
    try:
        value = int(value)
    except (TypeError, ValueError):
        value = fallback
    return max(minimum, min(maximum, value))


def merge_defaults(record, defaults):
    merged = deepcopy(defaults)
    for key, value in record.items():
        if isinstance(value, dict) and isinstance(merged.get(key), dict):
            merged[key] = merge_defaults(value, merged[key])
        else:
            merged[key] = value
    return merged


def enrich_vehicle_state(record, index):
    record = merge_defaults(record, FALLBACK_STATE)
    record["state_id"] = f"driver_vs_{index:03d}"

    battery_soc = clamp_number(record.get("battery_soc"), 0, 100, 60)
    record["battery_soc"] = battery_soc
    record["range_km"] = clamp_number(record.get("range_km"), 0, 400, round(battery_soc * 4))

    climate = record["climate"]
    climate["fan_speed"] = clamp_number(climate.get("fan_speed"), 0, 8, 3)
    climate["temp_driver"] = clamp_number(climate.get("temp_driver"), 18, 30, 22)
    climate["temp_passenger"] = clamp_number(climate.get("temp_passenger"), 18, 30, 23)
    climate["defrost"] = bool(climate.get("defrost", False))
    climate["recirculation"] = bool(climate.get("recirculation", False))
    climate["steering_heat"] = bool(climate.get("steering_heat", False))
    if climate.get("fan_direction") not in {"face", "feet", "windshield", "auto"}:
        climate["fan_direction"] = "face"

    windows = record["windows"]
    if "sunshade" in windows and "sunroof_shade" not in windows:
        windows["sunroof_shade"] = windows.pop("sunshade")
    windows.pop("sunshade", None)
    for key in ("driver", "passenger", "rear_left", "rear_right", "sunroof_shade"):
        windows[key] = clamp_number(windows.get(key), 0, 100, 0)

    body = record["body"]
    body["sunroof"] = clamp_number(body.get("sunroof"), 0, 100, 0)
    if body.get("trunk") not in {"closed", "open"}:
        body["trunk"] = "closed"
    if body.get("charge_port") not in {"closed", "open"}:
        body["charge_port"] = "closed"
    for mirror in ("left", "right"):
        if body["mirrors"].get(mirror) not in {"folded", "unfolded"}:
            body["mirrors"][mirror] = "unfolded"

    for seat_state in record["seats"].values():
        for device in ("seat_heat", "seat_cool", "massage"):
            seat_state[device] = clamp_number(seat_state.get(device), 0, 3, 0)

    display = record["display"]
    display["brightness"] = clamp_number(display.get("brightness"), 0, 100, 70)

    drive = record["drive"]
    if drive.get("drive_mode") not in {"eco", "normal", "sport"}:
        drive["drive_mode"] = "normal"
    if drive.get("regen_brake") not in {"low", "medium", "high"}:
        drive["regen_brake"] = "medium"
    if drive.get("adas_settings") not in {"enabled", "standby", "off"}:
        drive["adas_settings"] = "enabled"

    comfort = record["comfort"]
    if comfort.get("perfume_diffuser") not in {"off", "low", "medium", "high"}:
        comfort["perfume_diffuser"] = "low"
    comfort["privacy_mode"] = bool(comfort.get("privacy_mode", False))

    return record


def parse_jsonl_output(output_data):
    if output_data.startswith("```"):
        lines = output_data.splitlines()
        if lines and lines[0].startswith("```"):
            lines = lines[1:]
        if lines and lines[-1].startswith("```"):
            lines = lines[:-1]
        output_data = "\n".join(lines).strip()

    records = []
    for line in output_data.splitlines():
        line = line.strip()
        if not line:
            continue
        records.append(json.loads(line))
    return records


def generate_vehicle_state_data():
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        print("Please set NVIDIA_API_KEY, for example: set NVIDIA_API_KEY=nvapi-...")
        return

    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
    )

    output_path = os.path.join(
        os.path.dirname(__file__),
        "../../tests/fixtures/mock_data/vehicle/vehicle_state.jsonl",
    )
    output_path = os.path.abspath(output_path)

    print("Calling NVIDIA NIM API to generate vehicle state mock data...")

    prompt = """
Create exactly 20 JSONL records that simulate electric car vehicle states.
Each line must be one valid JSON object. Do not output markdown, explanations, or a JSON array.

Required schema for each line:
{"state_id":"driver_vs_001","battery_soc":0-100,"range_km":0-400,"climate":{"ac_on":true/false,"fan_speed":0-8,"temp_driver":18-30,"temp_passenger":18-30,"defrost":true/false,"fan_direction":"face|feet|windshield|auto","recirculation":true/false,"steering_heat":true/false},"windows":{"driver":0-100,"passenger":0-100,"rear_left":0-100,"rear_right":0-100,"sunroof_shade":0-100},"doors":{"locked":true/false},"body":{"sunroof":0-100,"mirrors":{"left":"folded|unfolded","right":"folded|unfolded"},"trunk":"closed|open","charge_port":"closed|open"},"seats":{"driver":{"seat_heat":0-3,"seat_cool":0-3,"massage":0-3},"passenger":{"seat_heat":0-3,"seat_cool":0-3,"massage":0-3},"rear_left":{"seat_heat":0-3,"seat_cool":0-3,"massage":0-3},"rear_right":{"seat_heat":0-3,"seat_cool":0-3,"massage":0-3}},"lights":{"ambient":"off|blue|white|warm|red","cabin_light":"off|on","headlight":"off|on|auto","fog_light":"off|on"},"display":{"brightness":0-100},"drive":{"drive_mode":"eco|normal|sport","regen_brake":"low|medium|high","adas_settings":"enabled|standby|off"},"comfort":{"perfume_diffuser":"off|low|medium|high","privacy_mode":true/false}}

Important:
- battery_soc 100 roughly means range_km 400, so range_km should be proportional to battery_soc.
- Use state_id values driver_vs_001 through driver_vs_020.
- Use sunroof_shade, not sunshade.
- Make the records diverse: driving, charging, parked, low battery, night driving, rainy weather, passenger comfort, and valet-like privacy situations.
"""

    results = []
    try:
        completion = client.chat.completions.create(
            model="meta/llama-3.1-70b-instruct",
            messages=[
                {
                    "role": "system",
                    "content": "You are a JSONL data generator. Output only valid JSONL with no extra text.",
                },
                {"role": "user", "content": prompt},
            ],
            temperature=0.7,
            top_p=1,
            max_tokens=6000,
        )

        output_data = completion.choices[0].message.content.strip()
        records = parse_jsonl_output(output_data)
        for index, record in enumerate(tqdm(records[:20]), start=1):
            results.append(enrich_vehicle_state(record, index))

    except Exception as exc:
        print(f"\nFailed to generate vehicle state data: {exc}")

    with open(output_path, "w", encoding="utf-8") as file:
        for record in results:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Generated vehicle state data at: {output_path}")
    print(f"Rows generated: {len(results)}")


if __name__ == "__main__":
    generate_vehicle_state_data()
