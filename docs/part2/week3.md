# Tuần 3: Triển khai Bộ đăng ký Công cụ và Trình thực thi (Registry & Executor)

Trong tuần này, dựa trên quyết định lựa chọn Tech Stack ở Tuần 1, chúng tôi tích hợp sức mạnh của **LangChain** và **LangGraph** để xây dựng lớp lõi quản lý công cụ. Đồng thời, xây dựng các API mô phỏng (Mock APIs) cho hệ thống Bản đồ, Điểm quan tâm (POI) và Mật độ giao thông để kiểm thử luồng thực thi.

---

## 1. Bộ đăng ký Công cụ (LangChain Tool Registry)
Thay vì tự viết hệ thống quản lý hàm thủ công, dự án tận dụng cơ chế đăng ký công cụ tiêu chuẩn của LangChain.

*   **Tính năng chính:**
    *   Sử dụng decorator `@tool` của LangChain để định nghĩa và tự động đóng gói các hàm Python thành các đối tượng công cụ mà LLM có thể hiểu được.
    *   Tự động sinh JSON Schema từ chữ ký hàm (Type Hint) và `docstring` nhờ sự hỗ trợ đắc lực từ Pydantic (tích hợp sẵn).
    *   Quản lý danh sách các công cụ bằng mảng `tools = [...]` để truyền trực tiếp vào mô hình ngôn ngữ lớn (ví dụ: `llm.bind_tools(tools)`).

---

## 2. Trình thực thi (LangGraph State Executor)
Tầng thực thi (Executor) được thiết kế dựa trên kiến trúc biểu đồ trạng thái (State Graph) của **LangGraph** nhằm đảm bảo an toàn tối đa:

1. **Bắt sự kiện (Tool Call Interception)**: Nhận các đối tượng `tool_calls` từ LLM Agent.
2. **Xác thực (Pydantic Validator)**: Tham số được Pydantic kiểm tra tự động trước khi chạy hàm. Bất kỳ lỗi định dạng nào cũng được báo lại ngay lập tức.
3. **Thực thi qua ToolNode**: Chuyển tiếp lệnh đã xác thực xuống API của xe hoặc Mock API.
4. **Cơ chế Tự phục hồi (Auto-Retry)**: LangGraph cho phép luồng thực thi quay ngược trở lại tác nhân Agent khi gặp lỗi (ví dụ: tham số vô lý, lỗi kết nối) để Agent tự sửa lỗi hoặc yêu cầu người dùng cung cấp lại thông tin.
5. **Xác nhận từ con người (Human-in-the-loop)**: Tạm dừng biểu đồ và chờ người dùng xác nhận đối với các tác vụ rủi ro cao (chuyển tiền sạc xe, gọi cấp cứu SOS).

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
