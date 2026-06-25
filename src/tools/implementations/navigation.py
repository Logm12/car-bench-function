import random
from src.tools.registry import register_tool
from src.tools.executor import RecoverableError
from src.tools.models import (
    MapViewArgs,
    PoiSearcherArgs,
    RoutePlannerArgs,
    SavedLocationsArgs,
    TrafficMonitorArgs,
    build_tool_schema,
)
from src.utils.mock_loader import find_mock_item, load_mock_data

# State tracker for testing retries
_retry_test_attempts = 0

ROUTE_PLANNER_SCHEMA = build_tool_schema(
    "navigation_route_planner",
    "Calculate a route to destination coordinates and return distance, duration, route ID, and routing mode.",
    RoutePlannerArgs,
)
POI_SEARCHER_SCHEMA = build_tool_schema(
    "navigation_poi_searcher",
    "Search for nearby or route-based points of interest such as charging stations, restaurants, parking, hospitals, cafes, or gas stations.",
    PoiSearcherArgs,
)
TRAFFIC_MONITOR_SCHEMA = build_tool_schema(
    "traffic_monitor",
    "Check traffic congestion, incidents, jam factor, and average speed for a named location or coordinates.",
    TrafficMonitorArgs,
)
MAP_VIEW_SCHEMA = build_tool_schema(
    "navigation_map_view",
    "Control the map UI: set 2D/3D view, set default/satellite theme, start navigation guidance, or stop navigation guidance.",
    MapViewArgs,
)
SAVED_LOCATIONS_SCHEMA = build_tool_schema(
    "saved_locations_manager",
    "List, save, or delete the driver's saved places such as Home, Work, or favorite destinations.",
    SavedLocationsArgs,
)

# Implementations
@register_tool(ROUTE_PLANNER_SCHEMA, schema_model=RoutePlannerArgs, concurrency_key="navigation")
def navigation_route_planner(dest_lat: float, dest_lng: float, dest_name: str = "Destination", avoid: str = "", routing_mode: str = "fast") -> dict:
    global _retry_test_attempts
    
    # Specific hook to test retry logic
    if dest_name == "RetryTest":
        _retry_test_attempts += 1
        if _retry_test_attempts < 3:
            raise RecoverableError(f"[Timeout] GPS connection unstable. Attempt {_retry_test_attempts} failed.")
        # Reset tracker for subsequent tests
        _retry_test_attempts = 0

    route_id = f"rt-{random.randint(1000, 9999)}"
    
    # Try finding destination in mock data
    mock_place = find_mock_item("navigation", "saved_places.jsonl", name=dest_name)
    if mock_place:
        distance = mock_place.get("distance_km", 15.0)
        duration = int(distance * 1.5)
        dest_lat = mock_place.get("lat", dest_lat)
        dest_lng = mock_place.get("lng", dest_lng)
    else:
        distance = round(random.uniform(5.0, 50.0), 1)
        duration = int(distance * 1.5)  # Estimate 1.5 min per km
    
    return {
        "status": "success",
        "route_id": route_id,
        "destination": dest_name,
        "coordinates": {"lat": dest_lat, "lng": dest_lng},
        "distance_km": distance,
        "duration_min": duration,
        "avoiding": avoid.split(",") if avoid else [],
        "mode": routing_mode,
        "message": f"Route to '{dest_name}' calculated: {distance}km in {duration} mins."
    }

# Mock retry config on function object to be picked up by Executor
navigation_route_planner.max_retries = 3
navigation_route_planner.retry_delay_sec = 0.1

@register_tool(POI_SEARCHER_SCHEMA, schema_model=PoiSearcherArgs, concurrency_key="navigation")
def navigation_poi_searcher(query: str, category: str = None, lat: float = 21.0285, lng: float = 105.8542, radius: float = 2000.0, route_id: str = None) -> dict:
    # Pre-canned mock POIs
    mock_pois = load_mock_data("navigation", "pois.jsonl")
    filtered = []
    for p in mock_pois:
        if (query and query.lower() in p.get("name", "").lower()) or (category and category.lower() == p.get("category", "").lower()):
            filtered.append(p)
            
    if not filtered:
        pois = [
            {"name": f"{query} A", "category": category or "cafe", "distance_meters": 350, "rating": 4.5, "status": "open"},
            {"name": f"{query} B", "category": category or "restaurant", "distance_meters": 1200, "rating": 4.8, "status": "open"}
        ]
    else:
        pois = filtered
    
    if category == "charging_station" or "charge" in query.lower():
        # Inject details about charger availability
        for p in pois:
            p["available_connectors"] = p.get("available_connectors", random.randint(0, 8))
            p["total_connectors"] = p.get("total_connectors", 8)
            p["connector_type"] = p.get("connector_type", "CCS2")
            p["station_id"] = p.get("station_id", f"station-{random.randint(100, 999)}")
            
    return {
        "status": "success",
        "search_center": {"lat": lat, "lng": lng},
        "radius_meters": radius,
        "route_id": route_id,
        "results": pois,
        "message": f"Found {len(pois)} points matching '{query}' in {radius}m radius."
    }

@register_tool(TRAFFIC_MONITOR_SCHEMA, schema_model=TrafficMonitorArgs, concurrency_key="navigation")
def traffic_monitor(location_query: str = None, lat: float = None, lng: float = None) -> dict:
    location = location_query or f"Coordinates ({lat}, {lng})"
    congestion = random.choice(["none", "light", "moderate", "heavy", "blocked"])
    avg_speed = {
        "none": 60,
        "light": 45,
        "moderate": 30,
        "heavy": 15,
        "blocked": 3
    }[congestion]
    
    return {
        "status": "success",
        "location": location,
        "congestion_level": congestion,
        "jam_factor": round(random.uniform(0.0, 10.0), 1),
        "average_speed_kph": avg_speed,
        "incidents": ["Minor accident in right lane"] if congestion == "heavy" else [],
        "message": f"Traffic status at '{location}' is {congestion.upper()} with avg speed {avg_speed}km/h."
    }

@register_tool(
    MAP_VIEW_SCHEMA,
    schema_model=MapViewArgs,
    read_only=False,
    concurrency_key="navigation",
)
def navigation_map_view(action: str, view: str = None, theme: str = None) -> dict:
    updates = {}
    if view:
        updates["view_mode"] = view
    if theme:
        updates["theme"] = theme
        
    action_messages = {
        "set_view": f"Map display updated to {view} view.",
        "set_theme": f"Map theme changed to {theme}.",
        "start_navigation": "Turn-by-turn navigation guidance activated.",
        "stop_navigation": "Navigation guidance stopped."
    }
    
    return {
        "status": "success",
        "action": action,
        "applied_settings": updates,
        "message": action_messages.get(action, f"Map action '{action}' executed successfully.")
    }

@register_tool(
    SAVED_LOCATIONS_SCHEMA,
    schema_model=SavedLocationsArgs,
    read_only=False,
    concurrency_key="navigation",
    state_change_policy=lambda args: args.get("action") in {"save", "delete"},
)
def saved_locations_manager(action: str, label: str = None, address: str = None, lat: float = None, lng: float = None) -> dict:
    if action == "list":
        mock_places = load_mock_data("navigation", "saved_places.jsonl")
        if not mock_places:
            mock_places = [
                {"label": "home", "address": "123 Ba Dinh, Hanoi", "lat": 21.036, "lng": 105.834},
                {"label": "work", "address": "Vinhomes Ocean Park, Gia Lam", "lat": 20.992, "lng": 105.952}
            ]
        return {
            "status": "success",
            "saved_places": mock_places
        }
    elif action == "save":
        return {
            "status": "success",
            "saved": {"label": label, "address": address, "lat": lat, "lng": lng},
            "message": f"Saved '{label}' successfully."
        }
    else: # delete
        return {
            "status": "success",
            "deleted_label": label,
            "message": f"Removed '{label}' from saved favorites."
        }
