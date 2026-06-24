# Tổng quan Hệ thống Trợ lý Xe hơi (Car Agent & Function Calling)

Dự án **Car Agent Function Calling** được thiết kế dưới dạng một kiến trúc đa tầng (multi-layered architecture) cho phép một Trợ lý ảo giao tiếp bằng ngôn ngữ tự nhiên và chuyển hóa yêu cầu thành lời gọi hàm có cấu trúc. 

Dự án được chia làm 2 phần chính:

## Phần 1: Car Intelligent Agent
*   **Mô tả:** Đóng vai trò là phần "não bộ", xử lý hội thoại với người dùng.
*   **Nhiệm vụ:** Nhận câu hỏi, suy luận, nhận diện ý định (Intent), quản lý lịch sử hội thoại nhiều lượt và chọn hành động phù hợp để tương tác với Function Calling.
*   **Sản phẩm bàn giao:** Prototype Agent cho in-car assistant.

## Phần 2: Car Function Calling Module
*   **Mô tả:** Đóng vai trò là phần "tay chân" - Tầng thực thi công cụ (Tool execution layer).
*   **Nhiệm vụ:** Trích xuất công cụ cùng đối số, xác thực tham số, thực thi logic nghiệp vụ (gọi Mock API, điều khiển xe, v.v.), xử lý lỗi, và trả về kết quả định dạng JSON chuẩn hóa.
*   **Sản phẩm bàn giao:** Hệ thống Registry - Validator - Executor.

👉 *Chi tiết các tác vụ thực hiện theo từng phần, vui lòng tham khảo [tasks.md](tasks.md).*
