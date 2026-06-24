# Tuần 4: Tích hợp Function Calling và Hội thoại Nhiều lượt (Multi-turn)

Tuần 4 là cột mốc quan trọng để hoàn thiện sức mạnh của Trợ lý, cấp cho Agent khả năng tương tác với các công cụ bên ngoài, đồng thời xử lý kịch bản giao tiếp tự nhiên nhiều lượt.

---

## 1. Tích hợp Module Function Calling
Chúng ta sẽ kích hoạt khả năng gọi hàm (Function Calling) ngay trong luồng hoạt động của Agent.
Quy trình hoạt động của Agent khi gọi hàm:
1. Agent quyết định cần gọi hàm ➔ Sinh ra mảng `tool_calls`.
2. Hệ thống chuyển điều khiển sang một Node thực thi công cụ.
3. Node công cụ trả kết quả (dữ liệu hoặc lỗi) dưới dạng `ToolMessage` gán vào State.
4. Trạng thái tự động quay lại nút Agent. Agent đọc kết quả từ `ToolMessage` và biên dịch nó thành ngôn ngữ nói tự nhiên cho người dùng.

**Ví dụ:** 
API thời tiết trả về `{"temp": 38, "condition": "sunny"}`. Agent sẽ không đọc các đoạn JSON khô khan này mà sẽ nói: *"Dạ, ngoài trời đang nắng nóng 38 độ, anh/chị chú ý sức khỏe nhé."*

## 2. Hội thoại Nhiều lượt (Multi-turn Conversation)
Trong thực tế, người dùng hiếm khi nói đủ thông tin trong một câu duy nhất. Hệ thống cần xử lý hội thoại nhiều lượt.

**Kịch bản thiếu tham số (Missing Arguments):**
*   **Người dùng:** "Gửi tin nhắn cho vợ tôi."
*   **Agent:** (Phát hiện hàm `send_message` yêu cầu nội dung tin nhắn nhưng chưa có). ➔ "Anh muốn gửi nội dung gì cho chị ạ?"
*   **Người dùng:** "Anh sẽ về muộn 30 phút nhé."
*   **Agent:** (Kết hợp ngữ cảnh lượt trước và lượt này). ➔ Thực thi hàm `send_message(target="vợ", content="Anh sẽ về muộn 30 phút nhé")`.

## 3. Xin quyền người dùng (Human-in-the-loop)
Khi tích hợp module thực thi, các tác vụ mang rủi ro cao phải được cấu hình dừng (interrupt) để xác nhận:
1. Agent lên kế hoạch gọi hàm `emergency_sos_trigger` hoặc `valet_guardian`.
2. LangGraph chặn luồng chạy (Interrupt before node).
3. HMI hiển thị thông báo "Xác nhận gửi tín hiệu khẩn cấp?" hoặc Agent hỏi bằng giọng nói.
4. Chỉ khi người lái trả lời "Đồng ý" hoặc bấm nút trên vô lăng, luồng mới được resume (tiếp tục) và gọi lệnh.

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
*   **FunReason-MT: Overcoming Complexity Barrier in Multi-Turn Function Calling (2025)** ([arXiv:2510.24645](https://arxiv.org/pdf/2510.24645))
    *   *Hỗ trợ cho:* Mục 2 (Hội thoại Nhiều lượt). Tập trung giải quyết trực tiếp bài toán thiếu tham số ở lượt hội thoại trước, giúp Agent nối chuỗi ngữ cảnh mượt mà để hỏi lại người dùng (ví dụ: "Gửi tin nhắn" -> "Gửi cho ai?") trước khi chính thức kích hoạt ToolNode.
