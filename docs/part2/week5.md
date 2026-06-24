# Tuần 5: Tích hợp Toàn trình, Kiểm thử và Gỡ lỗi (E2E Testing & Debugging)

Trong tuần này, Module Gọi hàm (Function Calling) ở Phần 2 sẽ được đưa vào bài kiểm tra khắt khe nhất: Thử nghiệm thực chiến toàn trình (End-to-End) với các API mô phỏng của xe.

---

## 1. Kiểm thử Toàn trình (End-to-End Testing)
Kiểm thử toàn trình đảm bảo dữ liệu chạy xuyên suốt không gặp gián đoạn từ đầu vào cho đến đầu ra:
*   **Khởi tạo Mock API:** Khởi động các API mô phỏng (Dẫn đường, Thời tiết, Điều khiển xe) trên môi trường Local.
*   **Chạy luồng khép kín:** 
    1. Giả lập một Tool Call JSON từ LLM đẩy xuống.
    2. Pydantic Validator kiểm duyệt tham số.
    3. LangGraph chuyển lệnh tới ToolNode.
    4. ToolNode gọi Mock API.
    5. Trả về kết quả JSON cho luồng State.
*   **Kiểm tra tính đồng thời (Parallel Tool Calling):** Đánh giá khả năng của Executor khi nhận cùng lúc 2 lệnh. Ví dụ: *"Giảm điều hòa xuống 20 độ và bật bài hát Sơn Tùng"*. Hệ thống phải thực thi đồng thời cả hàm `vehicle_control` và `multimedia_control` mà không bị khóa lẫn nhau (deadlock).

## 2. Gỡ lỗi Hệ thống (System Debugging)
Quá trình ghép nối các module thường phát sinh lỗi không lường trước. Các hạng mục cần rà soát và gỡ lỗi bao gồm:
*   **LLM Ảo giác tham số (Hallucination):** LLM đôi khi tự bịa ra các thông số không tồn tại (ví dụ: chế độ lái `flying_mode`). Cần tối ưu lại bản mô tả (Description) trong Tool Schema để ép LLM tuân thủ chặt chẽ ranh giới của công cụ.
*   **Rò rỉ bộ nhớ State (State Memory Leak):** Trong LangGraph, nếu mảng `messages` lưu trữ hội thoại mọc dài vô hạn sau nhiều ngày sử dụng xe, bộ nhớ sẽ cạn kiệt. Giải pháp là thiết lập cơ chế "cắt tỉa" (trimming) lịch sử, chỉ giữ lại ngữ cảnh của 10 câu nói gần nhất.
*   **Xung đột cổng API (Port Conflict):** Xử lý các tình huống Mock API bị sập hoặc tranh chấp tài nguyên mạng trong quá trình gọi hàm liên tục.

## 3. Hoàn thiện Tài liệu Kỹ thuật nội bộ
Đi đôi với việc gỡ lỗi, toàn bộ các quy trình thay đổi cấu trúc mã nguồn, tinh chỉnh Pydantic Field, hoặc cách bắt các mã lỗi mới (`ToolExecutionError`, `TimeoutError`) đều phải được cập nhật lại vào mã nguồn qua các Docstring để chuẩn bị cho giai đoạn bàn giao ở Tuần 6.

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Khi chạy kiểm thử toàn trình đa công cụ, các chiến lược xử lý đồng thời được tham khảo từ:
*   **CoALM: A Unified Conversational Agentic Language Model (2025)** ([arXiv:2502.08820](https://arxiv.org/pdf/2502.08820))
    *   *Hỗ trợ cho:* Mục 1 và Mục 2 (Kiểm thử E2E và Debug). Bài toán gỡ lỗi trong môi trường thực tế khi LLM phải vừa thực thi nhiều lệnh cùng lúc (Parallel Tool Calling) vừa phải duy trì trạng thái trò chuyện mượt mà.
