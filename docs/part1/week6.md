# Tuần 6: Tích hợp Agent Layer

Graph hiện tại:

```text
Input Guard -> Memory Read -> Decision -> Selector -> Agent
                                     \-> Clarification/Unsupported
Agent -> Confirmation -> Tools -> Refinement -> Agent
Final response -> Output Guard -> Memory Write
```

`AgentConnector` cung cấp interface `invoke` và `resume`, đồng thời chuẩn hóa các trạng thái `completed`, `clarification_required`, `confirmation_required`, `unsupported`, `blocked` và `failed`.

NVIDIA NIM được gọi qua `ChatOpenAI` với endpoint OpenAI-compatible. Import module và unit test không tạo network request.

Các tên ReAct, MRKL, Self-Refine, When2Call, Llama Guard, Mem0 và ToolSword chỉ xuất hiện ở module/tài liệu có mapping cụ thể; system prompt không còn được dùng để giả lập việc triển khai paper.
