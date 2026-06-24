from src.tools.registry import register_tool

# Schemas
WEATHER_ASSISTANT_SCHEMA = {
    "type": "function",
    "function": {
        "name": "weather_assistant",
        "description": "Fetch real-time weather forecasts, environmental indices (AQI, UV), and conditions by location.",
        "parameters": {
            "type": "object",
            "properties": {
                "location": {"type": "string", "description": "City or area name (e.g. 'Hanoi')."},
                "date": {"type": "string", "description": "Date keyword: 'today', 'tomorrow', or 'DD/MM/YYYY'."},
                "lat": {"type": "number"},
                "lon": {"type": "number"}
            }
        }
    }
}

WEB_KNOWLEDGE_SEARCHER_SCHEMA = {
    "type": "function",
    "function": {
        "name": "web_knowledge_searcher",
        "description": "Search the web for real-time news, general knowledge, cultural trends, lifestyle topics, and general questions.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Search query keywords."},
                "category": {"type": "string", "enum": ["news", "general", "sports", "lifestyle", "finance"]},
                "recency_filter": {"type": "string", "enum": ["day", "week", "month", "year"], "description": "Filter by publishing date range."}
            },
            "required": ["query"]
        }
    }
}

VEHICLE_TROUBLESHOOTER_KB_SCHEMA = {
    "type": "function",
    "function": {
        "name": "vehicle_troubleshooter_kb",
        "description": "Consult vehicle specifications manuals, chalanose fault warning codes, and search software FOTA release histories.",
        "parameters": {
            "type": "object",
            "properties": {
                "query": {"type": "string", "description": "Problem explanation or feature query (e.g. 'túi khí', 'lỗi sạc pin')."},
                "affected_area": {"type": "string", "enum": ["battery", "tires", "infotainment", "climate", "brakes", "adas", "motor"]},
                "error_code": {"type": "string", "description": "Warning dash indicator codes (e.g. 'DTC-102')."}
            },
            "required": ["query"]
        }
    }
}

# Implementations
@register_tool(WEATHER_ASSISTANT_SCHEMA)
def weather_assistant(location: str = "Hanoi", date: str = "today", lat: float = None, lon: float = None) -> dict:
    return {
        "status": "success",
        "location": location,
        "date": date,
        "temperature_c": 31,
        "condition": "Partly Cloudy",
        "humidity_pct": 78,
        "aqi": 85,
        "uv_index": 6,
        "message": f"Weather in '{location}' for {date} is 31°C, Partly Cloudy. AQI is 85 (Moderate)."
    }

@register_tool(WEB_KNOWLEDGE_SEARCHER_SCHEMA)
def web_knowledge_searcher(query: str, category: str = "general", recency_filter: str = "week") -> dict:
    return {
        "status": "success",
        "query": query,
        "category": category,
        "recency": recency_filter,
        "search_results": [
            {
                "title": f"Latest update on {query}",
                "summary": "This is a simulated news summary compiled from search index sources.",
                "source": "https://simulatednews.com/article/1"
            }
        ],
        "message": f"Found news/knowledge matching '{query}' under category '{category}'."
    }

@register_tool(VEHICLE_TROUBLESHOOTER_KB_SCHEMA)
def vehicle_troubleshooter_kb(query: str, affected_area: str = None, error_code: str = None) -> dict:
    solutions = {
        "battery": "Đảm bảo cắm sạc chắc chắn. Kiểm tra nhiệt độ pin trên taplo. Nếu lỗi lặp lại, sạc ở mức công suất thấp hơn.",
        "tires": "Kiểm tra áp suất lốp trực tiếp. Lốp tiêu chuẩn có áp suất 2.4 - 2.6 bar. Đến trung tâm dịch vụ gần nhất nếu lốp rách.",
        "infotainment": "Khởi động lại màn hình bằng cách giữ nút Volume trong 10 giây."
    }
    
    solution = solutions.get(affected_area, "Kiểm tra cẩm nang sử dụng xe ở trang 142 hoặc liên hệ Hotline VinFast 1900-232389.")
    
    return {
        "status": "success",
        "query": query,
        "affected_area": affected_area,
        "detected_error_code": error_code,
        "troubleshoot_guide": solution,
        "message": f"Troubleshooting result for '{query}': {solution}"
    }
