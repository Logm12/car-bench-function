# Tuần 6: Hoàn thiện Demo, Báo cáo & Tích hợp (Agent Layer)

Sau 5 tuần xây dựng kiến trúc, áp dụng bộ nhớ (Mem0), cơ chế suy luận (FunReason) và bảo mật (Llama Guard), trong Tuần 6, chúng ta đã chính thức **chuyển đổi hệ thống từ Mock (giả lập Regex) sang LLM thực tế (NVIDIA NIM Llama-3 70B)** thông qua nền tảng LangGraph.

## 1. Khởi tạo Biểu đồ Trạng thái (StateGraph)
Sử dụng `langgraph`, luồng xử lý của hệ thống Agent được thiết kế rõ ràng thành một cỗ máy trạng thái vô hạn (finite state machine):

*   **State:** Lưu trữ `MessagesState`, kế thừa toàn bộ bối cảnh (context) hội thoại của người dùng, giúp Agent nhớ được các câu lệnh nhiều lượt (Multi-turn conversational).
*   **Agent Node:** Đóng vai trò là "Bộ não". Nhận `System Prompt` (CoALM philosophy), tiếp nhận dữ liệu đầu vào và quyết định: trả lời người dùng trực tiếp hay kích hoạt gọi hàm (Tool Calling).
*   **Tool Node:** Đóng vai trò là "Đôi tay". Thay vì chạy hàm nội bộ của LangChain, hệ thống đã được *Custom* để gọi thẳng tới tầng `Executor` thuộc dự án.

## 2. Kích hoạt NVIDIA NIM & Llama 3
Khác với các Tutorial dùng OpenAI gpt-4 thông thường, dự án của chúng ta đã tích hợp thành công NVIDIA NIM (thông qua `langchain-nvidia-ai-endpoints`) với mô hình `meta/llama-3.1-70b-instruct`. Llama 3 nổi bật ở khả năng:
*   Tuân thủ sát sao định dạng JSON Schema mà hệ thống yêu cầu (xLAM philosophy).
*   Độ trễ thấp (Low-latency), rất quan trọng cho các ứng dụng trên xe hơi.

## 3. Thử nghiệm Đầu cuối (End-to-End Testing)
Hệ thống đã sẵn sàng cho Báo cáo cuối khóa với các kịch bản E2E:
1.  **Dẫn đường tránh cao tốc:** Agent nhận lệnh, trích xuất điểm đến và gọi `navigation_route_planner`.
2.  **Đặt lịch trạm sạc EV:** Agent gọi `charging_reservation_system` với ID trạm và chuẩn sạc.
3.  **Điều khiển nhà thông minh (Smart Home Gateway):** Agent tự hiểu "Cửa cuốn" tương đương biến `device: garage_door`.
4.  **Cứu hộ khẩn cấp SOS:** Bắt buộc kích hoạt cờ `dispatch_ambulance`.

## 4. Hướng dẫn Chạy Demo cuối khóa
Để bắt đầu demo, chạy lệnh sau trong Terminal (đảm bảo đã cài đủ thư viện `langchain`, `langgraph` và có Key NVIDIA NIM):

```bash
$env:NVIDIA_API_KEY="nvapi-..."
python src/main.py
```

Chúc mừng bạn đã hoàn thiện hệ thống Tác nhân Trợ lý ảo cực kỳ tiên tiến!
