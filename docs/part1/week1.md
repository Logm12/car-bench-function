# Tuần 1: Kiến trúc Hệ thống, Môi trường và Các tình huống sử dụng (Use Cases)

Trong tuần đầu tiên của Phần 1, chúng ta sẽ đặt nền móng cho **Trợ lý Xe hơi Thông minh** bằng việc xác định rõ kiến trúc tổng thể, chuẩn bị công cụ và phân tích hành vi người lái.

---

## 1. Kiến trúc Lớp Tác nhân (Agent Layer)
Trợ lý xe hơi được thiết kế làm cầu nối giao tiếp bằng ngôn ngữ tự nhiên giữa người lái và hệ thống. Trong đó, Lớp Tác nhân (Agent) đóng vai trò là "bộ não" trung tâm với các nhiệm vụ:
*   Nghe và phân tích ngôn ngữ tự nhiên của người lái.
*   Hiểu và phân loại ý định (intent) một cách chính xác.
*   Duy trì bộ nhớ ngữ cảnh để xử lý các đoạn hội thoại đứt đoạn.
*   Ra quyết định phản hồi trực tiếp hoặc sinh ra quyết định gọi hàm để đưa xuống hệ thống xử lý bên dưới.

## 2. Cài đặt Môi trường
Dự án sử dụng các công nghệ hiện đại chuyên biệt cho việc phát triển Agent:
*   **Ngôn ngữ:** Python 3.10+
*   **Framework:** **LangChain** (quản lý Prompt, kết nối LLM) và **LangGraph** (xây dựng luồng hội thoại trạng thái - stateful workflow).
*   **Mô hình ngôn ngữ:** Tích hợp API của các LLM mạnh mẽ hỗ trợ tốt tiếng Việt và Function Calling (như OpenAI GPT-4o, Gemini 1.5 Pro).

## 3. Xác định Tình huống sử dụng (Use Cases)
Trợ lý cần đáp ứng được 4 nhóm nhu cầu chính của người dùng khi đang lái xe:
1.  **Điều khiển tính năng xe (Vehicle Control):** Hạ cửa sổ, bật điều hòa, chỉnh sấy ghế, đổi màu đèn nội thất.
2.  **Thông tin & Giải trí (Infotainment):** Bật podcast, mở nhạc Spotify, tìm đài radio.
3.  **Di chuyển & Điều hướng (Navigation):** Tìm đường đến trạm sạc gần nhất, kiểm tra tình trạng tắc đường, dẫn đường về nhà.
4.  **Hỗ trợ khẩn cấp & Tiện ích:** Gọi điện thoại không chạm, gọi SOS, kiểm tra sổ tay hướng dẫn sửa chữa khi hiện đèn báo lỗi.

## 4. Phân loại Ý định (Intent Classification)
Để xử lý chính xác, mỗi câu nói của người dùng sẽ được phân loại vào 1 trong 3 luồng (Intent) sau:
*   **Action Intent:** Yêu cầu thực thi lệnh (Ví dụ: *"Bật điều hòa 24 độ"*). Luồng này bắt buộc phải kích hoạt Function Calling.
*   **Knowledge/Query Intent:** Hỏi thông tin hoặc hỏi tình trạng (Ví dụ: *"Lốp xe bơm mấy cân là chuẩn?"*, *"Thời tiết hôm nay sao?"*). Luồng này kích hoạt công cụ tra cứu (RAG/Web Search).
*   **Chit-chat Intent:** Trò chuyện phiếm (Ví dụ: *"Hôm nay bạn thấy thế nào?"*). Luồng này chỉ cần LLM trả lời trực tiếp mà không cần gọi hàm.

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Khi thiết kế kiến trúc phân loại ý định (Intent) và luồng hoạt động tổng thể, hãy tham khảo:
*   **xLAM: A Family of Large Action Models to Empower AI Agent Systems (2024)** ([arXiv:2409.03215](https://arxiv.org/pdf/2409.03215))
    *   *Hỗ trợ cho:* Mục 1 và 4. Thay vì dùng LLM chung chung (General LLM), paper định nghĩa "Large Action Model" chuyên biệt cho tác vụ điều khiển (Action), giúp tăng độ chính xác tuyệt đối khi phân loại ý định và gọi hàm xe hơi.
*   **LLM Multi-Agent Systems: Challenges and Open Problems (2024)** ([arXiv:2402.05120](https://arxiv.org/pdf/2402.05120))
    *   *Hỗ trợ cho:* Mục 1 (Kiến trúc Lớp Tác nhân). Cập nhật mới nhất về việc thiết kế luồng đa tác nhân (Multi-agent Flow). Thay vì 1 Agent ôm đồm, hệ thống chia thành "Agent Điều hướng", "Agent Giải trí", và "Agent Điều phối" giúp dễ quản lý và debug hơn.
