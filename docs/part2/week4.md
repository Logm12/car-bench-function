# Tuần 4: Xác thực Tham số, Xử lý Lỗi và Cơ chế Tự động Thử lại (Pydantic & LangGraph Retry)

Tiếp nối kiến trúc LangChain/LangGraph đã thiết lập, trong tuần này, hệ thống Function Calling được nâng cấp thêm các tính năng đảm bảo tính ổn định và an toàn, tận dụng triệt để sức mạnh của Pydantic và biểu đồ trạng thái.

---

## 1. Cơ chế Xác thực Tham số (Pydantic Validator)
Thay vì tự viết mã xác thực thủ công, hệ thống sử dụng **Pydantic** được tích hợp sâu trong định nghĩa công cụ của LangChain. Khi LLM xuất ra đối số, Pydantic sẽ tự động kiểm tra:

*   **Trường bắt buộc (`required`):** Đảm bảo LLM không bỏ quên các tham số thiết yếu (ví dụ: thiếu `dest_lat` khi lập lộ trình).
*   **Kiểm tra kiểu dữ liệu:** Ép kiểu tự động hoặc ném ra ngoại lệ `ValidationError` nếu tham số truyền vào sai kiểu hoàn toàn.
*   **Kiểm tra giá trị biên (Field Constraints):**
    *   Giá trị số: Sử dụng `Field(ge=16.0, le=32.0)` để giới hạn nhiệt độ điều hòa trong khoảng an toàn.
    *   Chuỗi ký tự: Sử dụng định nghĩa `Literal` hoặc `Enum` để giới hạn danh sách giá trị hợp lệ (ví dụ: loại đầu sạc EV chỉ được phép là `CCS2`, `CHAdeMO`, `Type2`).

---

## 2. Chuẩn hóa Xử lý Lỗi (Error Handling trong LangGraph)
Hệ thống tận dụng cơ chế kiểm soát của LangGraph. Khi một node trong graph gặp sự cố, nó trả về thông điệp lỗi cụ thể dưới dạng `ToolMessage` vào bộ nhớ hội thoại:

| Loại lỗi | Nguyên nhân | Hướng xử lý của LangGraph |
|---|---|---|
| `ValidationError` | LLM truyền sai kiểu dữ liệu, thiếu tham số bắt buộc hoặc vi phạm điều kiện Pydantic Field. | Bắt lỗi trực tiếp tại ToolNode, chuyển trạng thái quay ngược lại LLM kèm nguyên nhân lỗi để LLM tự sửa lại tham số. |
| `ToolExecutionError` | Hàm thực thi bên dưới (Mock API/CAN Bus) trả về lỗi phần cứng hoặc logic xử lý. | Phản hồi lại mã lỗi và thông báo chi tiết cho Agent để Agent giải thích bằng giọng nói lại cho người dùng. |
| `TimeoutError` | API mô phỏng phản hồi quá chậm hoặc mất kết nối mạng. | Kích hoạt cơ chế Node Retry tích hợp sẵn của mạng lưới LangGraph. |

---

## 3. Cơ chế Tự phục hồi Thông minh (Agentic Auto-Retry)
Sự khác biệt lớn nhất và cũng là ưu điểm tuyệt đối khi dùng LangGraph là khả năng **tự phục hồi nhờ tác nhân suy luận (Agentic Retry)** thay vì chỉ retry mạng ngốc nghếch (dumb retry):

*   **Dumb Retry (Thử lại kết nối):** Đối với các lỗi gián đoạn mạng như `TimeoutError`, LangGraph tự động chạy lại ToolNode theo cấu hình số lần và thời gian chờ (exponential backoff).
*   **Agentic Retry (Tự sửa tham số gọi hàm):** Khi gặp `ValidationError`, thay vì sập chương trình, ToolNode trả về một thông báo dạng text: `"Lỗi: nhiệt độ 100 độ C vượt quá giới hạn tối đa 32 độ C"`. Graph sẽ vòng lại nút LLM. LLM đọc thông báo này, nhận ra lỗi sai logic của mình, tự động sinh ra Tool Call mới với giá trị nhiệt độ `32` hợp lệ và tiếp tục gọi hàm.

---

## 4. Quản lý Trạng thái Thực thi (State Management)
Luồng thực thi không sử dụng các chuỗi trạng thái rời rạc thủ công nữa mà dựa trên **State Dictionary** của LangGraph. Trạng thái thực thi của toàn bộ phiên hội thoại được quản lý nghiêm ngặt qua mảng `messages`:
1. `HumanMessage`: Yêu cầu khởi tạo của lái xe.
2. `AIMessage` (có chứa thuộc tính `tool_calls`): Ý định gọi hàm do Agent quyết định.
3. `ToolMessage`: Kết quả trả về thành công hoặc lỗi (`ValidationError`) từ ToolNode.
4. `AIMessage`: Phản hồi cuối cùng trả về cho người lái xe sau khi lệnh đã hoàn tất.

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Để lập trình cơ chế Validator và Agentic Retry mượt mà, hãy tham khảo giải pháp của:
*   **FunReason: Enhancing LLMs' Function Calling via Self-Refinement (2025)** ([arXiv:2505.20192](https://arxiv.org/pdf/2505.20192))
    *   *Hỗ trợ cho:* Mục 1 và Mục 3 (Cơ chế Validator và Auto-Retry). Minh họa cực kỳ dễ hiểu cơ chế **Agentic Retry**: Khi Pydantic ném lỗi (Validation Error), hệ thống không sập mà bắt LLM tự soi lại lỗi của mình (Self-Refinement) và sinh lại JSON chuẩn xác.
