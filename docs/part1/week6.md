# Tuần 6: Tích hợp Agent Layer

Graph hiện tại:

```text
Input Guard -> Memory Read -> Decision -> Agent
                           \-> Clarification/Unsupported
Agent -> Confirmation -> Tools -> Refinement -> Agent
Final response -> Output Guard -> Memory Write
```

`AgentConnector` cung cấp interface `invoke` và `resume`, đồng thời chuẩn hóa các trạng thái `completed`, `clarification_required`, `confirmation_required`, `unsupported`, `blocked` và `failed`.

NVIDIA NIM được gọi qua `ChatOpenAI` với endpoint OpenAI-compatible. Import module và unit test không tạo network request.

Các paper liên quan được ghi rõ trong [paper implementation matrix](../paper_implementation_matrix.md).
