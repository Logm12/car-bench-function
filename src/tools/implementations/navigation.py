import random
from src.tools.registry import register_tool
from src.tools.executor import RecoverableError

# State tracker for testing retries
_retry_test_attempts = 0

# Schemas
ROUTE_PLANNER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "navigation_route_planner",
        "description": "Calculate and preview routes between locations or coordinates. Specify destination and routing mode.",
        "parameters": {
            "type": "object",
            "properties": {
                "dest_lat": {"type": "number", "description": "Destination latitude."},
                "dest_lng": {"type": "number", "description": "Destination longitude."},
                "dest_name": {"type": "string", "description": "Display name of destination."},
                "avoid": {"type": "string", "description": "Comma-separated list of items to avoid, e.g., 'toll,highway,ferry'."},
                "routing_mode": {"type": "string", "enum": ["fast", "short", "eco"], "description": "Routing optimization type."}
            },
            "required": ["dest_lat", "dest_lng"]
        }
    }
}

POI_SEARCHER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "navigation_poi_searcher",
        "description": "Search for points of interest (restaurants, gas stations, EV charging, parking, hospitals) near a center coordinate or along a route.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Keyword or POI name (e.g. 'VinFast Charging Station')."},
                "category": {"type": "string", "enum": ["gas_station", "charging_station", "restaurant", "parking", "hospital", "cafe"]},
                "lat": {"type": "number", "description": "Search center latitude."},
                "lng": {"type": "number", "description": "Search center longitude."},
                "radius": {"type": "number", "description": "Search radius in meters (default 2000)."},
                "route_id": {"type": "string", "description": "Filter POIs along an active route ID."}
            },
            "required": ["query"]
        }
    }
}

TRAFFIC_MONITOR_SCHEMA = {
    "type": "function",
    "function": {
        "name": "traffic_monitor",
        "description": "Check real-time traffic updates, congestion status, incidents, and average speed of a location.",
        "parameters": {
            "type": "object",
            "properties": {
                "location_query": {"type": "string", "description": "Road name or coordinates to query."},
                "lat": {"type": "number"},
                "lng": {"type": "number"}
            }
        }
    }
}

MAP_VIEW_SCHEMA = {
    "type": "function",
    "function": {
        "name": "navigation_map_view",
        "description": "Control navigation display theme (satellite/default), view mode (2D/3D), map zoom, orientation, and start or stop active turn-by-turn guidance.",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["set_view", "set_theme", "start_navigation", "stop_navigation"]},
                "view": {"type": "string", "enum": ["2d", "3d"]},
                "theme": {"type": "string", "enum": ["default", "satellite"]}
            },
            "required": ["action"]
        }
    }
}

SAVED_LOCATIONS_SCHEMA = {
    "type": "function",
    "function": {
        "name": "saved_locations_manager",
        "description": "Manage user's favorite locations (home, work, favorites list).",
        "parameters": {
            "type": "object",
            "properties": {
                "action": {"type": "string", "enum": ["save", "list", "delete"]},
                "label": {"type": "string", "description": "Label such as 'home', 'work', or custom description."},
                "address": {"type": "string"},
                "lat": {"type": "number"},
                "lng": {"type": "number"}
            },
            "required": ["action"]
        }
    }
}

# Implementations
@register_tool(ROUTE_PLANNER_SCHEMA)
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

@register_tool(POI_SEARCHER_SCHEMA)
def navigation_poi_searcher(query: str, category: str = None, lat: float = 21.0285, lng: float = 105.8542, radius: float = 2000.0, route_id: str = None) -> dict:
    # Pre-canned mock POIs
    pois = [
        {"name": f"{query} A", "category": category or "cafe", "distance_meters": 350, "rating": 4.5, "status": "open"},
        {"name": f"{query} B", "category": category or "restaurant", "distance_meters": 1200, "rating": 4.8, "status": "open"}
    ]
    
    if category == "charging_station" or "charge" in query.lower():
        # Inject details about charger availability
        for p in pois:
            p["available_connectors"] = random.randint(0, 8)
            p["total_connectors"] = 8
            p["connector_type"] = "CCS2"
            p["station_id"] = f"station-{random.randint(100, 999)}"
            
    return {
        "status": "success",
        "search_center": {"lat": lat, "lng": lng},
        "radius_meters": radius,
        "route_id": route_id,
        "results": pois,
        "message": f"Found {len(pois)} points matching '{query}' in {radius}m radius."
    }

@register_tool(TRAFFIC_MONITOR_SCHEMA)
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

@register_tool(MAP_VIEW_SCHEMA)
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

@register_tool(SAVED_LOCATIONS_SCHEMA)
def saved_locations_manager(action: str, label: str = None, address: str = None, lat: float = None, lng: float = None) -> dict:
    if action == "list":
        return {
            "status": "success",
            "saved_places": [
                {"label": "home", "address": "123 Ba Dinh, Hanoi", "lat": 21.036, "lng": 105.834},
                {"label": "work", "address": "Vinhomes Ocean Park, Gia Lam", "lat": 20.992, "lng": 105.952}
            ]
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
