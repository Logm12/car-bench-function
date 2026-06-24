# Tuần 1: Nghiên cứu Hệ thống Hiện tại và Xác định Phạm vi API

## 1. Luồng Gọi Hàm (Function Calling Flow)
Quy trình xử lý một câu lệnh từ người dùng đến khi thực thi thành công diễn ra qua 5 bước chính:

```mermaid
sequenceDiagram
    autonumber
    actor User as Người dùng
    participant Agent as Car Intelligent Agent
    participant FC as Function Calling Layer
    participant Sys as Vehicle Hardware / API Simulation

    User->>Agent: "Tăng nhiệt độ điều hòa bên lái lên 24 độ"
    Note over Agent: Phân tích ngữ cảnh & Intent<br/>Trích xuất công cụ: climate_control<br/>Arguments: {device: "temp", value: "24", position: "driver"}
    Agent->>FC: Gửi yêu cầu Tool Call (JSON Schema)
    
    rect rgb(240, 248, 255)
        Note over FC: 1. Đối chiếu Schema trong Registry<br/>2. Chạy Validator kiểm tra tham số<br/>3. Chuyển đổi kiểu dữ liệu
    end
    
    alt Tham số hợp lệ
        FC->>Sys: Thực thi hàm điều khiển điều hòa (climate_control)
        Sys-->>FC: Phản hồi kết quả: {status: "success", temp: 24}
        FC-->>Agent: Trả về Structured JSON Response
        Agent-->>User: "Dạ, em đã đặt nhiệt độ điều hòa bên lái lên 24 độ rồi ạ."
    else Tham số KHÔNG hợp lệ / Lỗi thực thi
        FC-->>Agent: Trả về mã lỗi: {status: "error", error_code: "INVALID_ARGUMENT", message: "..."}
        Note over Agent: Thực hiện chiến lược Auto-Retry<br/>hoặc Hỏi lại người dùng để làm rõ thông tin
        Agent-->>User: "Dạ, giá trị nhiệt độ yêu cầu không hợp lệ. Anh/chị muốn đặt mấy độ ạ?"
    end
```

---

## 2. Xác định Phạm vi Công cụ & API được Hỗ trợ

Qua việc nghiên cứu [tools_schema_ref.md](file:///d:/car-agent-function-call/docs/tools_schema_ref.md), chúng tôi xác định danh mục công cụ sẽ được tổ chức lại để tối ưu hóa hiệu suất trích xuất của LLM và tránh trùng lặp:

### 2.1. Các nhóm công cụ kế thừa và gom nhóm (Refactored)
*   **`vehicle_control` (Gom 9 công cụ điều khiển cơ bản):**
    *   *Mô tả:* Điều khiển điều hòa (AC, quạt, hướng gió, nhiệt độ), sưởi/lọc ghế, đóng mở cửa kính/cửa sổ trời, đèn cabin/headlight, chế độ lái (ADAS) và độ sáng màn hình.
    *   *Lý do:* Giảm số lượng công cụ trong Prompt giúp giảm Token cost và tăng độ chính xác khi LLM trích xuất schema.
*   **`multimedia_control` (Đổi tên từ `media_control`):**
    *   *Mô tả:* Điều khiển phát nhạc, radio, podcast, audiobook (play, pause, next, prev, tua nhanh).
*   **`communication_control` (Đổi tên từ `phone_manager`):**
    *   *Mô tả:* Thực hiện cuộc gọi thoại, tra cứu danh bạ, hiển thị lịch sử cuộc gọi và quản lý luồng xác nhận cuộc gọi.

### 2.2. Nhóm công cụ Bản đồ & Di chuyển (Navigation Group)
*   **`navigation_route_planner` (Đổi tên từ `compute_routes`):** Lập lộ trình từ A đến B, hỗ trợ tránh trạm thu phí, đường cao tốc, tối ưu hóa tuyến đường (nhanh nhất, ngắn nhất, tiết kiệm nhất).
*   **`navigation_poi_searcher` (Đổi tên từ `search_places`):** Tìm kiếm điểm quan tâm (trạm xăng, trạm sạc EV, nhà hàng, bệnh viện) dọc tuyến đường hoặc quanh vị trí hiện tại.
*   **`navigation_map_view` (Đổi tên từ `map_control`):** Bật tắt chế độ xem bản đồ 2D/3D, theme vệ tinh, bắt đầu/dừng dẫn đường.
*   **`traffic_monitor` (Đổi tên từ `check_traffic`):** Kiểm tra tình trạng ùn tắc giao thông thời gian thực.
*   **`saved_locations_manager` (Đổi tên từ `saved_places`):** Quản lý địa điểm yêu thích (nhà riêng, công ty).

### 2.3. Nhóm Thông tin & Tiện ích (Information Group)
*   **`weather_assistant` (Đổi tên từ `weather`):** Tra cứu thời tiết theo vị trí hiện tại hoặc vị trí cụ thể.
*   **`web_knowledge_searcher` (Gom từ `web_search`, `news_search`, `lifestyle`):** Tra cứu tin tức thời sự, thể thao, văn hóa hoặc thông tin tổng hợp trên mạng.
*   **`vehicle_troubleshooter_kb` (Gom từ `vinfast_kb`, `vehicle_troubleshoot`, `software_release`):** Tra cứu cẩm nang hướng dẫn sử dụng xe, chẩn đoán lỗi cảnh báo trên taplo và thông tin bản cập nhật phần mềm FOTA.

### 2.4. Nhóm Công cụ Đột phá Mới (New Features)
Để tăng tính cạnh tranh và đáp ứng nhu cầu thực tế của xe điện thông minh ngày nay, chúng tôi thiết kế thêm 4 công cụ mới:
1.  **`charging_reservation_system`:** Tìm kiếm, kiểm tra trạng thái khả dụng đầu sạc EV thời gian thực và đặt chỗ trước tại trạm sạc.
2.  **`smart_home_gateway`:** Điều khiển các thiết bị nhà thông minh (mở cổng garage, bật điều hòa nhà, tắt đèn) trực tiếp từ xe hơi khi đang di chuyển về nhà.
3.  **`valet_guardian`:** Kích hoạt chế độ gửi xe (giới hạn tốc độ tối đa, khóa hộc đồ cá nhân, ẩn thông tin danh bạ/tin nhắn trên màn hình trung tâm, cảnh báo nếu xe di chuyển ra khỏi vùng an toàn).
4.  **`emergency_sos_trigger`:** Kích hoạt cuộc gọi khẩn cấp SOS khi xảy ra va chạm, tự động gửi định vị GPS hiện tại và thông tin y tế của chủ xe tới dịch vụ cứu hộ.

---

## 3. Lựa chọn Tech Stack cho Dự án

Dựa trên yêu cầu của hệ thống về khả năng xử lý hội thoại phức tạp, luồng suy luận đa bước và quản lý thực thi công cụ hiệu quả, dự án quyết định lựa chọn các tiêu chuẩn công nghệ sau:

1. **Ngôn ngữ lập trình:** Python 3.10+ (Đảm bảo Type Hint đầy đủ cho hệ thống).
2. **Framework cốt lõi:** Kế thừa sức mạnh của **LangChain** và **LangGraph**.
   * **LangChain:** Quản lý giao tiếp với LLM, tự động sinh JSON Schema cho công cụ và xử lý bộ nhớ ngữ cảnh.
   * **LangGraph:** Quản lý luồng trạng thái (Stateful Workflow) của Agent, xử lý các tác vụ phức tạp như Auto-Retry khi gọi hàm lỗi hoặc vòng lặp xin ý kiến người dùng (Human-in-the-loop).
3. **Data Validation:** Sử dụng thư viện `Pydantic` (chuẩn công nghiệp đi kèm LangChain) để định nghĩa cấu trúc dữ liệu khắt khe và tự động xác thực đối số truyền vào các hàm.
4. **Tool Registry:** Tận dụng module `@tool` của LangChain để định nghĩa và đăng ký các công cụ điều khiển xe hơi một cách nhanh chóng.

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Khi thiết lập luồng gọi hàm tổng thể, cấu trúc hệ thống được dựa trên:
*   **When2Call: Learning to Call Tools at the Right Time** ([arXiv:2504.18851](https://arxiv.org/pdf/2504.18851))
    *   *Hỗ trợ cho:* Mục 1 (Luồng Gọi Hàm - Function Calling Flow). Bài toán cốt lõi xác định *khi nào* LLM nên sử dụng Tool và khi nào nên tự trả lời, tối ưu hóa quá trình quyết định trong kiến trúc LangChain/LangGraph.
