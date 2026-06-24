# Tool Schema Reference

Nguồn sự thật của schema là các Pydantic model trong `src/tools/models.py`. Registry sinh OpenAI-compatible JSON Schema từ các model này.

| Tool | Read-only | Concurrency key | Cần xác nhận |
|---|---:|---|---|
| `vehicle_control` | Không | `vehicle` | Không |
| `multimedia_control` | Không | `media` | Không |
| `navigation_route_planner` | Có | `navigation` | Không |
| `navigation_poi_searcher` | Có | `navigation` | Không |
| `traffic_monitor` | Có | `navigation` | Không |
| `navigation_map_view` | Không | `navigation` | Không |
| `saved_locations_manager` | Không | `navigation` | Không |
| `weather_assistant` | Có | `information` | Không |
| `web_search` | Có | `information` | Không |
| `vehicle_troubleshooter_kb` | Có | `information` | Không |
| `charging_reservation_system` | Không | `charging` | `reserve`, `cancel` |
| `valet_guardian` | Không | `safety` | `activate`, `deactivate` |
| `emergency_sos_trigger` | Không | `safety` | Luôn luôn |

Tool cùng `concurrency_key` chạy tuần tự; các nhóm độc lập có thể chạy song song. `weather_assistant` và `web_search` vẫn trả dữ liệu mock.

```mermaid
flowchart TB
    Registry[Tool Registry]
    Registry --> Vehicle[Vehicle]
    Registry --> Navigation[Navigation]
    Registry --> Information[Information]
    Registry --> Safety[Safety and charging]

    Vehicle --> vehicle_control
    Vehicle --> multimedia_control

    Navigation --> navigation_route_planner
    Navigation --> navigation_poi_searcher
    Navigation --> traffic_monitor
    Navigation --> navigation_map_view
    Navigation --> saved_locations_manager

    Information --> weather_assistant
    Information --> web_search
    Information --> vehicle_troubleshooter_kb

    Safety --> charging_reservation_system
    Safety --> valet_guardian
    Safety --> emergency_sos_trigger
```

Để xem schema JSON thực tế:

```powershell
python -c "import json, src.tools.implementations; from src.tools.registry import registry; print(json.dumps(registry.list_schemas(), indent=2, ensure_ascii=False))"
```
