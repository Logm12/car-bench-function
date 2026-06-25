# Tool Schema Reference

Nguồn sự thật của schema là các Pydantic model trong `src/tools/models.py`. Registry sinh OpenAI-compatible JSON Schema từ các model này.

Nhóm vehicle được tách thành các tool nhỏ theo miền thao tác. Decision step chọn đúng tool theo description và schema arguments trong Registry.

| Tool | Read-only | Concurrency key | Cần xác nhận |
|---|---:|---|---|
| `battery_soc` | Có | `vehicle` | Không |
| `climate_control` | Không | `vehicle` | Không |
| `seat_control` | Không | `vehicle` | Không |
| `body_control` | Không | `vehicle` | Không |
| `light_control` | Không | `vehicle` | Không |
| `display_control` | Không | `vehicle` | Không |
| `drive_system` | Không | `vehicle` | `adas_settings` |
| `comfort_control` | Không | `vehicle` | Không |
| `media_control` | Không | `media` | Không |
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

## Vehicle and Media Tools

| Tool | Phạm vi |
|---|---|
| `battery_soc` | Mức pin, tầm hoạt động ước tính, trạng thái sạc |
| `climate_control` | Điều hòa, nhiệt độ, quạt, sấy kính, hướng gió, lấy gió trong, sưởi vô lăng |
| `seat_control` | Sưởi ghế, làm mát ghế, massage ghế |
| `body_control` | Cửa kính, cửa sổ trời, rèm cửa sổ trời, gương, khóa, cốp, cổng sạc |
| `light_control` | Đèn nội thất, đèn cabin, đèn pha, đèn sương mù |
| `display_control` | Độ sáng màn hình |
| `drive_system` | Chế độ lái, phanh tái sinh, ADAS |
| `comfort_control` | Nước hoa, chế độ riêng tư |
| `media_control` | Phát/tạm dừng/dừng/chuyển bài, tìm kiếm, radio, source, shuffle, repeat, playlist |

```mermaid
flowchart TB
    Registry[Tool Registry]
    Registry --> Vehicle[Vehicle]
    Registry --> Media[Media]
    Registry --> Navigation[Navigation]
    Registry --> Information[Information]
    Registry --> Safety[Safety and charging]

    Vehicle --> climate_control
    Vehicle --> battery_soc
    Vehicle --> seat_control
    Vehicle --> body_control
    Vehicle --> light_control
    Vehicle --> display_control
    Vehicle --> drive_system
    Vehicle --> comfort_control
    Media --> media_control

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
