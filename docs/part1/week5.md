# Tuần 5: Guardrails, lỗi và quan sát

## Llama Guard

`GuardrailService` gọi model guard riêng qua NVIDIA NIM cho cả input và output. Rule local chỉ chặn sớm một số prompt injection rõ ràng; kết quả chính đến từ model adapter.

Nếu guard API lỗi, graph ghi `guard_error` và cấm mọi tool thay đổi trạng thái. Câu trả lời trực tiếp vẫn có thể được tạo nhưng output không được phát nếu chưa kiểm duyệt an toàn.

## Error taxonomy

- `INVALID_ARGUMENTS`: refinement hoặc hỏi lại.
- `TOOL_NOT_FOUND`/`TOOL_NOT_SELECTED`: quay lại decision layer.
- `EXECUTION_TIMEOUT`: Executor đã retry, Agent chỉ giải thích kết quả.
- `TOOL_EXECUTION_ERROR`: lỗi nghiệp vụ, không được bọc thành success.

## Paper liên quan

[Llama Guard 3](https://arxiv.org/abs/2408.15190) được tích hợp qua model API. Taxonomy ô tô là policy mở rộng của dự án.
