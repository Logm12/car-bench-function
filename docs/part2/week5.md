# Tuần 5: Tích hợp Hệ thống với Agent, Kiểm thử và Gỡ lỗi (Agent Integration & Testing)

Tuần này tập trung vào việc kết nối module Function Calling với Trợ lý ảo (Car Intelligent Agent) từ Phần 1, xử lý hội thoại nhiều lượt (multi-turn conversation) và xây dựng hệ thống ghi log chi tiết phục vụ cho gỡ lỗi (debugging).

---

## 1. Cơ chế Tích hợp Trực quan (Agent Connector)
Đầu nối Agent (`agent_connector.py`) đóng vai trò điều phối luồng thông tin giữa Mô hình ngôn ngữ lớn (LLM) và lớp thực thi công cụ.

```
                  ┌───────────────────────────────┐
                  │    User Input (Giọng nói/Text) │
                  └───────────────┬───────────────┘
                                  ▼
                  ┌───────────────────────────────┐
                  │    Car Intelligent Agent      │◄───────┐
                  └───────────────┬───────────────┘        │
                                  ▼ (Tool Call Request)    │
                  ┌───────────────────────────────┐        │
                  │     Agent Connector           │        │
                  └───────────────┬───────────────┘        │
                                  ▼                        │
                  ┌───────────────────────────────┐        │
                  │   Function Calling Module     │        │
                  │   (Validation & Execution)    │        │
                  └───────────────┬───────────────┘        │
                                  ▼ (Tool Result JSON)     │
                  ┌───────────────────────────────┐        │
                  │     Agent Connector           │────────┘
                  └───────────────────────────────┘
```

*   **Quy trình 2-Phase Response:**
    *   **Phase 1 (Suy luận & Chọn công cụ):** Agent nhận câu lệnh của người dùng kèm theo danh mục Schema từ Registry. LLM phân tích ngữ cảnh và trả về cấu trúc yêu cầu gọi hàm.
    *   **Phase 2 (Thực thi & Trả lời):** Connector bắt lấy yêu cầu này, chuyển tiếp sang lớp Executor để xử lý thực tế, sau đó đẩy ngược kết quả JSON cho LLM. LLM tổng hợp thông tin để đưa ra câu trả lời tự nhiên nhất cho người lái.

---

## 2. Quản lý Hội thoại Nhiều lượt (Multi-turn Conversation)
Trong môi trường xe hơi, người dùng thường đưa ra câu lệnh thiếu thông tin hoặc mập mờ (ambiguous). Hệ thống Function Calling hỗ trợ xử lý linh hoạt:

1.  **Thiếu tham số bắt buộc:** 
    *   *Người dùng:* "Tìm đường đi cho anh."
    *   *Agent phân tích:* Công cụ `navigation_route_planner` yêu cầu tham số `dest_lat` và `dest_lng`.
    *   *Xử lý:* Trả về lỗi xác thực `MISSING_ARGUMENTS`. Agent lưu trạng thái hội thoại và hỏi lại: "Dạ, anh muốn đi đến đâu ạ?".
    *   *Người dùng:* "Hồ Gươm."
    *   *Agent hoàn thiện:* Tra cứu tọa độ Hồ Gươm thông qua `navigation_poi_searcher` và gọi hàm lập tuyến đường.
2.  **Làm rõ ý định (Clarification):**
    *   Nếu người dùng yêu cầu điều chỉnh âm lượng mà không chỉ định nguồn phát (nhạc giải trí hay bản đồ), Agent sẽ hỏi lại thay vì tự ý thay đổi.

---

## 3. Hệ thống Ghi nhật ký và Kiểm thử (Logging & Testing)

### 3.1. Nhật ký hoạt động (Telemetry Logging)
Hệ thống lưu trữ lịch sử gọi hàm dưới định dạng chuẩn JSON để kỹ sư dễ dàng theo dõi hiệu năng hệ thống:
```json
{
  "timestamp": "2026-06-24T15:12:00Z",
  "session_id": "sess-987654",
  "tool_name": "charging_reservation_system",
  "arguments": {
    "action": "reserve",
    "station_id": "station-045",
    "connector_type": "CCS2",
    "duration_min": 60
  },
  "execution_time_ms": 145,
  "status": "SUCCESS",
  "response": {
    "status": "success",
    "reservation_id": "res-998877",
    "slot_number": 4,
    "est_cost": "150,000 VND"
  }
}
```

### 3.2. Chiến lược Kiểm thử (Testing Strategy)
*   **Kiểm thử hộp đen (Black-box testing):** Truyền các đoạn hội thoại thực tế của người dùng để đánh giá khả năng trích xuất đối số của LLM.
*   **Kiểm thử hộp trắng (White-box testing):** Viết các test case tự động kiểm tra biên trị tham số (ví dụ: nhiệt độ sưởi ghế ngoài khoảng 1-3, mã PIN valet mode sai định dạng).
