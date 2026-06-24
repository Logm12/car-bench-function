# Tuần 3: Xây dựng Pipeline Cơ bản: Nhận lệnh, Suy luận và Chọn hành động

Bước sang tuần 3, chúng ta hiện thực hóa sơ đồ của tuần 2 thành mã nguồn thực tế, xây dựng một Pipeline thông minh để Agent không chỉ hiểu câu lệnh rõ ràng mà còn có khả năng "suy luận ngược".

---

## 1. Khả năng Suy luận Ngữ cảnh (Reasoning)
Một trợ lý thông thường chỉ phản hồi với các lệnh "cứng" (như: *"Bật điều hòa 24 độ"*). Nhưng Trợ lý Thông minh cần có khả năng **suy luận** (Reasoning) từ các câu nói ẩn ý của con người.

**Cơ chế hoạt động:**
LLM sẽ sử dụng tư duy phân tích ngữ cảnh để chuyển hóa lời than phiền thành hành động:
*   *"Tôi hơi lạnh"* ➔ Agent suy luận ➔ Gọi hàm tăng nhiệt độ điều hòa hoặc bật sưởi ghế.
*   *"Sắp hết kính râm rồi, chói quá"* ➔ Agent suy luận ➔ Gọi hàm kéo rèm che nắng (sunroof shade).
*   *"Bé nhà tôi đang ngủ"* ➔ Agent suy luận ➔ Gọi hàm giảm âm lượng loa phía sau và chỉnh nhiệt độ êm dịu.

## 2. Dynamic Tool Binding (Chọn công cụ động)
Thay vì nhồi nhét toàn bộ 20+ công cụ vào Prompt một lúc (gây tốn chi phí token và dễ làm LLM nhầm lẫn), chúng tôi tối ưu Pipeline bằng cách:
1. Chạy một bộ phân loại cực nhanh (Classifier) để xác định ngữ cảnh hiện tại (ví dụ: đang ở ngữ cảnh `Navigation` hay `Media`).
2. Chỉ `bind_tools` những công cụ thuộc nhóm phù hợp vào LLM.
    * Ví dụ: Nếu người dùng hỏi đường, Agent chỉ được nạp nhóm công cụ Bản đồ & Di chuyển.

## 3. Xây dựng Nút Agent trong LangGraph
Mã nguồn của nút `AgentNode` sẽ đảm nhiệm việc gọi API LLM.
*   **Đầu vào:** Biến `state` chứa toàn bộ lịch sử `messages`.
*   **Đầu ra:** 
    *   Nếu trả lời luôn: Bổ sung thêm 1 `AIMessage` với nội dung text.
    *   Nếu gọi hàm: Bổ sung `AIMessage` chứa danh sách `tool_calls`. Biểu đồ LangGraph sẽ sử dụng Conditional Edge (Cạnh có điều kiện) để rẽ nhánh luồng chạy sang Node thực thi công cụ.

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Để code được một Pipeline có khả năng "Suy luận", hãy áp dụng logic từ:
*   **FunReason: Enhancing LLMs' Function Calling via Self-Refinement (2025)** ([arXiv:2505.20192](https://arxiv.org/pdf/2505.20192))
    *   *Hỗ trợ cho:* Mục 1 (Khả năng Suy luận Ngữ cảnh). Phương pháp cực kỳ mới giúp LLM tự "suy luận lại" (Self-Refinement) để hiểu rõ ẩn ý và tìm ra đúng hàm cần gọi (ví dụ: nghe "Tôi lạnh quá" sẽ tự suy luận ra hành động `set_temperature`).
