# Tuần 1: Phạm vi Tool Call Layer

Runtime chỉ hỗ trợ 19 tool:

| Nhóm | Tool |
|---|---|
| Vehicle | `climate_control`, `seat_control`, `body_control`, `light_control`, `display_control`, `drive_system`, `comfort_control`, `media_control` |
| Navigation | `navigation_route_planner`, `navigation_poi_searcher`, `traffic_monitor`, `navigation_map_view`, `saved_locations_manager` |
| Information | `weather_assistant`, `web_search`, `vehicle_troubleshooter_kb` |
| Safety | `charging_reservation_system`, `valet_guardian`, `emergency_sos_trigger` |

Không có `smart_home_gateway`, `communication_control` hoặc các tool lifestyle ngoài xe. Weather và web search là hai ngoại lệ thông tin được cho phép nhưng backend hiện vẫn là mock.

Decision Layer quyết định khi nào gọi tool trước khi Tool Call Layer nhận request. Điều này tách bài toán When2Call khỏi validation/execution.
