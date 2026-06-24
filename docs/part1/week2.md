# Tuần 2: Thiết kế Luồng hoạt động, Prompt và Quản lý Trạng thái

Tuần này tập trung vào việc thổi hồn cho Trợ lý thông qua `System Prompt` và xây dựng cấu trúc bộ nhớ để Trợ lý có thể trò chuyện tự nhiên như một con người.

---

## 1. Thiết kế System Prompt
System Prompt đóng vai trò là "bộ não" định hình tính cách và quy tắc ứng xử của Agent.
**Yêu cầu đối với Prompt của Trợ lý Xe hơi:**
*   **Ngắn gọn, súc tích:** Vì người lái xe không có thời gian nghe những câu trả lời quá dài.
*   **Thân thiện, chuyên nghiệp:** Luôn xưng hô phù hợp (Dạ, vâng, thưa anh/chị).
*   **An toàn là số 1:** Không tự ý đồng ý các lệnh nguy hiểm (tắt phanh khẩn cấp, tăng tốc độ) mà không có sự xác nhận.

**Ví dụ System Prompt:**
```text
Bạn là ViVi, một trợ lý xe hơi thông minh của VinFast.
Tính cách của bạn: Nhanh nhẹn, thân thiện, và luôn ưu tiên sự an toàn.
Quy tắc trả lời:
1. Trả lời cực kỳ ngắn gọn, không lan man giải thích dài dòng.
2. Nếu người dùng yêu cầu bật/tắt thiết bị, hãy sử dụng các công cụ được cung cấp. Không tự bịa ra kết quả.
3. Khi người dùng ra lệnh không rõ ràng, hãy chủ động hỏi lại thông tin (ví dụ: "Anh muốn chỉnh điều hòa bên trái hay bên phải ạ?").
```

## 2. Thiết kế Luồng hoạt động (Agent Flow)
Luồng xử lý một vòng lặp hội thoại cơ bản:
1. **Lắng nghe (Input):** Nhận văn bản người dùng (đã chuyển từ Giọng nói sang Văn bản - STT).
2. **Cập nhật Ngữ cảnh:** Thêm câu nói mới vào danh sách `messages` của LangGraph.
3. **Phân tích (Reasoning):** LLM phân tích Intent và đối chiếu với danh sách các Tool khả dụng.
4. **Quyết định (Decision):** Trả về câu trả lời trực tiếp HOẶC sinh ra JSON gọi hàm.
5. **Đọc kết quả (Output):** Chuyển văn bản thành giọng nói (TTS) để phát ra loa xe.

## 3. Quản lý Trạng thái Hội thoại (State Management)
Sử dụng cấu trúc `StateGraph` của LangGraph để theo dõi trạng thái:
*   Mọi lượt trao đổi được lưu trong mảng `messages`.
*   Trợ lý có khả năng duy trì ngữ cảnh. Ví dụ:
    *   *Người dùng:* "Tìm cho tôi quán phở gần đây." (Agent gọi `navigation_poi_searcher`)
    *   *Người dùng:* "Dẫn đường đến quán thứ 2 đi." (Agent tự hiểu đích đến dựa vào lịch sử, không cần hỏi lại tên quán).

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Khi lập trình phần Quản lý Trạng thái và System Prompt, code của bạn nên triển khai các khái niệm từ:
*   **Mem0: Building Production-Ready AI Agents with Scalable Long-Term Memory (2025)** ([arXiv:2504.19413](https://arxiv.org/pdf/2504.19413))
    *   *Hỗ trợ cho:* Mục 3 (Quản lý Trạng thái). Cung cấp kiến trúc "Tầng bộ nhớ" (Memory Layer) siêu việt, dễ triển khai mà không cần tới Knowledge Graph phức tạp. Hệ thống tự động trích xuất, hợp nhất (consolidate) và lưu trữ thói quen của tài xế vào cơ sở dữ liệu Vector để chữa bệnh "mất trí nhớ ngắn hạn" của LLM giữa các chuyến đi.
*   **CoALM: Conversational Agentic Language Model (2025)** ([arXiv:2502.08820](https://arxiv.org/pdf/2502.08820))
    *   *Hỗ trợ cho:* Mục 1 (Thiết kế System Prompt & Luồng). Giải quyết bài toán thực tế nan giải: làm sao để 1 Agent vừa giỏi nói chuyện phiếm thân thiện (Chit-chat) vừa giỏi gọi hàm chính xác (Agentic) mà không bị "rối trí".
