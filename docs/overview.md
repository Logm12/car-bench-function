# Tổng quan hệ thống

Dự án gồm hai lớp chính:

## Agent Layer

- Input/output moderation qua Llama Guard API.
- Truy xuất và cập nhật memory dài hạn qua Mem0.
- When2Call Decision Gate với bốn lựa chọn hữu hạn.
- Tool Selector chỉ chọn tên có trong Registry.
- Agent dùng NVIDIA NIM và chỉ bind schema đã chọn.
- Clarification, HITL và refinement được biểu diễn thành node LangGraph riêng.

## Tool Call Layer

- Registry lưu callable, Pydantic model và metadata an toàn.
- Validator từ chối tham số thừa, sai kiểu, sai biên và thiếu điều kiện theo action.
- Executor tách validation error, business error và timeout.
- Tool độc lập chạy song song; tool xung đột chạy tuần tự.

Phạm vi runtime là 13 tool trong [tools_schema_ref.md](tools_schema_ref.md). Ma trận paper nằm tại [paper_implementation_matrix.md](paper_implementation_matrix.md).
