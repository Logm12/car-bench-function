# Tổng quan hệ thống

Dự án gồm hai lớp chính:

```mermaid
flowchart LR
    User[Người dùng] --> CLI[CLI / AgentConnector]
    CLI --> Agent[Agent Layer]
    Agent --> Decision[Decision + Tool Selection]
    Agent --> Memory[Mem0 Memory]
    Agent --> Guard[Llama Guard]
    Decision --> Tools[Tool Call Layer]
    Tools --> Registry[Registry]
    Tools --> Validator[Validator]
    Tools --> Executor[Executor]
    Executor --> Builtins[20 built-in car tools]
    Agent --> Response[Phản hồi]
    Response --> User
```

## Agent Layer

- Input/output moderation qua Llama Guard API.
- Truy xuất và cập nhật memory dài hạn qua Mem0.
- Decision step với bốn lựa chọn hữu hạn và danh sách tool hợp lệ.
- Agent dùng NVIDIA NIM và chỉ bind schema đã chọn.
- Clarification, HITL và refinement được biểu diễn thành node LangGraph riêng.

## Tool Call Layer

- Registry lưu callable, Pydantic model và metadata an toàn.
- Validator từ chối tham số thừa, sai kiểu, sai biên và thiếu điều kiện theo action.
- Executor tách validation error, business error và timeout.
- Tool độc lập chạy song song; tool xung đột chạy tuần tự.

Phạm vi runtime là 20 tool trong [tools_schema_ref.md](tools_schema_ref.md). Ma trận paper nằm tại [paper_implementation_matrix.md](paper_implementation_matrix.md).

## Luồng tool call

```mermaid
sequenceDiagram
    participant A as Agent
    participant D as Decision
    participant R as Registry
    participant V as Validator
    participant E as Executor
    participant T as Tool

    A->>D: Gửi hội thoại và tool catalog
    D->>R: Đọc danh sách schema hợp lệ
    R-->>D: Tool schema đã đăng ký
    D-->>A: decision + selected_tools
    A->>R: bind_tools(selected_tools)
    A->>E: tool_calls
    E->>V: validate_arguments
    V-->>E: cleaned_args hoặc lỗi
    E->>T: Thực thi tool hợp lệ
    T-->>E: Kết quả
    E-->>A: ToolMessage
```
