# Tổng quan hệ thống

Dự án gồm hai lớp chính:

```mermaid
flowchart LR
    User[Người dùng] --> CLI[CLI / AgentConnector]
    CLI --> Agent[Agent Layer]
    Agent --> Decision[Decision Gate]
    Agent --> Selector[Tool Selector]
    Agent --> Memory[Mem0 Memory]
    Agent --> Guard[Llama Guard]
    Selector --> Tools[Tool Call Layer]
    Tools --> Registry[Registry]
    Tools --> Validator[Validator]
    Tools --> Executor[Executor]
    Executor --> Builtins[13 built-in car tools]
    Agent --> Response[Phản hồi]
    Response --> User
```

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

## Luồng tool call

```mermaid
sequenceDiagram
    participant A as Agent
    participant S as Selector
    participant R as Registry
    participant V as Validator
    participant E as Executor
    participant T as Tool

    A->>S: Gửi hội thoại cần chọn tool
    S->>R: Đọc danh sách schema hợp lệ
    R-->>S: Tool schema đã đăng ký
    S-->>A: selected_tools
    A->>R: bind_tools(selected_tools)
    A->>E: tool_calls
    E->>V: validate_arguments
    V-->>E: cleaned_args hoặc lỗi
    E->>T: Thực thi tool hợp lệ
    T-->>E: Kết quả
    E-->>A: ToolMessage
```
