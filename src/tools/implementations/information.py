from src.tools.registry import register_tool
from src.tools.models import (
    VehicleTroubleshooterArgs,
    WeatherAssistantArgs,
    WebSearchArgs,
    build_tool_schema,
)
from src.utils.mock_loader import find_mock_item

WEATHER_ASSISTANT_SCHEMA = build_tool_schema(
    "weather_assistant",
    "Get weather for a city or coordinates, including condition, temperature, humidity, AQI, UV index, and forecast.",
    WeatherAssistantArgs,
)
WEB_SEARCH_SCHEMA = build_tool_schema(
    "web_search",
    "Search general current information outside vehicle and navigation data, such as news, sports, lifestyle, or finance topics.",
    WebSearchArgs,
)
VEHICLE_TROUBLESHOOTER_KB_SCHEMA = build_tool_schema(
    "vehicle_troubleshooter_kb",
    "Look up vehicle troubleshooting guidance from manuals, known fault codes, and component-specific knowledge.",
    VehicleTroubleshooterArgs,
)

# Implementations
@register_tool(WEATHER_ASSISTANT_SCHEMA, schema_model=WeatherAssistantArgs, concurrency_key="information")
def weather_assistant(location: str = "Hanoi", date: str = "today", lat: float = None, lon: float = None) -> dict:
    weather_data = find_mock_item("information", "weather.jsonl", city=location)
    
    if weather_data:
        temp = weather_data.get("temperature_c", weather_data.get("temperature", 30))
        condition = weather_data.get("condition", "Unknown")
        humidity = weather_data.get("humidity_pct", weather_data.get("humidity"))
        return {
            "status": "success",
            "location": location,
            "date": date,
            "temperature_c": temp,
            "condition": condition,
            "humidity_pct": humidity,
            "aqi": weather_data.get("aqi"),
            "uv_index": weather_data.get("uv_index"),
            "forecast": weather_data.get("forecast"),
            "message": f"Weather in '{location}' for {date} is {temp}°C, {condition}."
        }
    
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

@register_tool(WEB_SEARCH_SCHEMA, schema_model=WebSearchArgs, concurrency_key="information")
def web_search(query: str, category: str = "general", recency_filter: str = "week") -> dict:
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

@register_tool(
    VEHICLE_TROUBLESHOOTER_KB_SCHEMA,
    schema_model=VehicleTroubleshooterArgs,
    concurrency_key="information",
)
def vehicle_troubleshooter_kb(query: str, affected_area: str = None, error_code: str = None) -> dict:
    kb_data = find_mock_item("vehicle", "troubleshoot_kb.jsonl", issue=query)
    
    if kb_data:
        solution = kb_data.get("solution", "Không tìm thấy hướng dẫn chi tiết.")
    else:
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
