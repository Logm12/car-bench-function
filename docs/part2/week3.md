# Tuần 3: Triển khai Bộ đăng ký Công cụ và Trình thực thi (Registry & Executor)

Trong tuần này, chúng tôi tập trung phát triển lớp lõi (Core layer) chịu trách nhiệm đăng ký công cụ và tự động ánh xạ lời gọi hàm từ Agent đến đúng hàm Python xử lý. Đồng thời xây dựng các API mô phỏng (Mock APIs) cho hệ thống Bản đồ, Điểm quan tâm (POI) và Mật độ giao thông.

---

## 1. Bộ đăng ký Công cụ (Tool Registry)
`Registry` hoạt động như một cơ sở dữ liệu tập trung lưu trữ metadata (JSON Schema) và con trỏ hàm (callable reference) của các công cụ.

*   **Tính năng chính:**
    *   Cung cấp decorator `@register_tool` để đăng ký nhanh các hàm xử lý.
    *   Quản lý danh sách các tool khả dụng để xuất ra schema định dạng chuẩn cung cấp cho LLM Agent.
    *   Tìm kiếm nhanh thông tin hàm dựa vào `tool_name`.

---

## 2. Trình thực thi (Executor)
`Executor` nhận yêu cầu dạng chuỗi JSON hoặc Dictionary từ Agent (bao gồm tên hàm và các đối số), sau đó thực hiện:
1.  Truy xuất hàm tương ứng từ `Registry`.
2.  Kiểm tra sự tồn tại của hàm.
3.  Gọi thực thi hàm đó với các đối số truyền vào.
4.  Đóng gói phản hồi dưới dạng cấu trúc chuẩn: `{ "status": "success/error", "data": ..., "error": ... }`.

---

## 3. Thiết kế Mock API Dẫn đường & Giao thông

Để chứng minh khả năng thực thi, chúng tôi lập trình 3 Mock API sau:

### 3.1. Kế hoạch Tuyến đường (`navigation_route_planner`)
Mô phỏng tính toán tuyến đường giữa hai điểm tọa độ.
*   *Đầu vào:* Tọa độ đích (`dest_lat`, `dest_lng`), tùy chọn tránh (`avoid`), chế độ lái (`routing_mode`).
*   *Đầu ra mô phỏng:* 
    *   Mã tuyến đường `route_id`.
    *   Quãng đường (km), thời gian di chuyển dự kiến (phút).
    *   Danh sách chỉ dẫn cơ bản (waypoints) và trạm thu phí nếu có.

### 3.2. Điểm Quan tâm dọc đường (`navigation_poi_searcher`)
Tìm kiếm trạm sạc EV, trạm xăng hoặc nhà hàng quanh tọa độ hoặc dọc theo tuyến đường đang chạy (`route_id`).
*   *Đầu vào:* Từ khóa tìm kiếm, thể loại (`gas_station`, `charging_station`), bán kính tìm kiếm.
*   *Đầu ra mô phỏng:* Danh sách các địa điểm kèm khoảng cách thực tế và trạng thái hoạt động (ví dụ: số cổng sạc EV đang trống).

### 3.3. Giám sát Giao thông (`traffic_monitor`)
Cung cấp thông tin tắc nghẽn thời gian thực cho một tuyến đường cụ thể.
*   *Đầu vào:* Tọa độ hoặc địa danh cần kiểm tra.
*   *Đầu ra mô phỏng:* Mức độ ùn tắc (`light`, `moderate`, `heavy`), tốc độ trung bình của xe chạy trên đoạn đường này, các sự kiện đột xuất (tai nạn, công trường đang thi công).

Chi tiết mã nguồn của Registry và các Mock API này được triển khai trong thư mục [src/](file:///d:/car-agent-function-call/src/) của dự án.
