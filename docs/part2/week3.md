# Tuần 3: Registry và Executor

## Registry

`ToolDefinition` gom callable, schema, Pydantic model, read-only flag, concurrency key và confirmation policy. API decorator cũ `@register_tool(schema)` vẫn được giữ để không phá test/custom tools.

`list_schemas(names)` chỉ trả schema thuộc exact allowlist do Selector tạo. Đây là ranh giới ngăn Agent nhìn thấy tool không liên quan.

## Executor

Executor thực hiện theo thứ tự Registry lookup -> Pydantic validation -> retry transport -> business result normalization. `execute_many` chạy các concurrency group độc lập bằng thread pool và giữ nguyên thứ tự kết quả.

Kết quả tool chứa `status=error` được chuyển thành `TOOL_EXECUTION_ERROR`, không còn bị bọc thành outer success.
