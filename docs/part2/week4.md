# Tuần 4: Xác thực Tham số, Xử lý Lỗi và Cơ chế Tự động Thử lại (Validation, Error Handling & Retry)

Trong tuần này, hệ thống Function Calling được nâng cấp thêm các tính năng đảm bảo tính ổn định và an toàn, bao gồm việc kiểm tra chặt chẽ tham số đầu vào của Agent và tự phục hồi khi gặp lỗi dịch vụ mô phỏng.

---

## 1. Cơ chế Xác thực Tham số (Argument Validator)
Trước khi gọi hàm thực tế, lớp `Validator` sẽ đối chiếu các đối số (arguments) mà LLM Agent trích xuất được với định nghĩa JSON Schema đã đăng ký:

*   **Kiểm tra sự tồn tại của trường bắt buộc (`required`):** Đảm bảo Agent không bỏ quên các tham số thiết yếu (ví dụ: `dest_lat`, `dest_lng` khi lập lộ trình).
*   **Kiểm tra kiểu dữ liệu:** Ép kiểu tự động hoặc báo lỗi nếu tham số truyền vào sai kiểu (ví dụ: truyền tọa độ dưới dạng chuỗi chữ thay vì số thực `float`).
*   **Kiểm tra ràng buộc giá trị biên:**
    *   Giá trị số: `minimum`, `maximum` (ví dụ: nhiệt độ điều hòa phải nằm trong khoảng $16.0^\circ\text{C}$ đến $32.0^\circ\text{C}$).
    *   Chuỗi ký tự: đối chiếu danh sách `enum` cho phép (ví dụ: loại đầu sạc EV phải là một trong các loại `CCS2`, `CHAdeMO`, `Type2`, `Supercharger`).

---

## 2. Chuẩn hóa Mã Lỗi (Standardized Error Codes)
Hệ thống định nghĩa danh mục mã lỗi rõ ràng giúp Agent hiểu rõ lý do thất bại và đưa ra câu hỏi tương tác phù hợp cho người dùng:

| Mã lỗi (Error Code) | Nguyên nhân | Hướng xử lý của Agent |
|---|---|---|
| `TOOL_NOT_FOUND` | Agent gọi một hàm không được định nghĩa trong registry. | Ghi log hệ thống, báo lại người dùng không hỗ trợ tính năng này. |
| `INVALID_ARGUMENTS` | Sai kiểu dữ liệu, thiếu tham số bắt buộc hoặc vượt quá giá trị biên. | Phản hồi lại lỗi cụ thể của tham số để Agent tự động sửa đổi hoặc hỏi lại người lái. |
| `EXECUTION_TIMEOUT` | API phản hồi quá chậm (quá thời gian timeout quy định). | Kích hoạt cơ chế tự động thử lại (Auto-retry). |
| `HARDWARE_ERROR` | Mất kết nối CAN Bus với phần cứng xe (điều hòa, cửa xe). | Yêu cầu người lái kiểm tra thủ công hoặc hiển thị cảnh báo lên màn hình. |

---

## 3. Cơ chế Tự động Thử lại (Auto-Retry Mechanism)
Đối với các lỗi mang tính chất tạm thời (như `EXECUTION_TIMEOUT` hoặc lỗi mạng mô phỏng), trình thực thi `Executor` sẽ tự động thử lại dựa trên cấu hình của từng công cụ:

*   **Tham số cấu hình:**
    *   `max_retries`: Số lần thử lại tối đa (mặc định là 3).
    *   `retry_delay_sec`: Khoảng thời gian chờ giữa các lần thử lại (mặc định tăng dần theo cấp số nhân - Exponential Backoff để tránh làm quá tải hệ thống).
*   **Điều kiện retry:** Chỉ thử lại khi mã lỗi thuộc nhóm lỗi tạm thời, không thử lại với lỗi `INVALID_ARGUMENTS` hay `TOOL_NOT_FOUND` để tránh lặp vô hạn.

---

## 4. Quản lý Trạng thái Thực thi (Execution Lifecycle)
Mỗi tiến trình gọi hàm sẽ đi qua các trạng thái tuần tự sau để phục vụ logging và hiển thị giao diện HMI:

```
[IDLE] ➔ [VALIDATING] ➔ [EXECUTING] ── (Thất bại tạm thời) ──➔ [RETRYING]
                              │                                    │
                              ├─ (Thành công) ➔ [SUCCESS]          │
                              │                                    │
                              └─ (Lỗi nghiêm trọng/Hết lượt) ➔ [FAILED]
```
