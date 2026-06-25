# Tuần 1: Phạm vi Tool Call Layer

Runtime hỗ trợ 20 tool:

| Nhóm | Tool |
|---|---|
| Vehicle | `battery_soc`, `climate_control`, `seat_control`, `body_control`, `light_control`, `display_control`, `drive_system`, `comfort_control`, `media_control` |
| Navigation | `navigation_route_planner`, `navigation_poi_searcher`, `traffic_monitor`, `navigation_map_view`, `saved_locations_manager` |
| Information | `weather_assistant`, `web_search`, `vehicle_troubleshooter_kb` |
| Safety | `charging_reservation_system`, `valet_guardian`, `emergency_sos_trigger` |

Không có `smart_home_gateway`, `communication_control` hoặc tool lifestyle ngoài xe. Weather và web search hiện dùng backend mock.

Decision Layer quyết định khi nào gọi tool và tool nào được phép bind trước khi Tool Call Layer nhận request.
