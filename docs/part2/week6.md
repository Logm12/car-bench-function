# Tuần 6: Trạng thái hoàn thiện Tool Call Layer

Các phần đã có code và test:

- Registry metadata và exact schema filtering.
- Pydantic models cho 19 tool.
- Executor retry, business-error normalization và grouped parallel execution.
- When2Call Decision Gate cùng constrained Selector.
- Self-Refine-style bounded refinement và pending intent cho `ASK_FOLLOW_UP`.
- LangGraph HITL interrupt/resume.
- Llama Guard và Mem0 adapters.

Các phần chưa được xác minh trong test mặc định:

- Model call thật tới NVIDIA NIM.
- Mem0 thật với embedding endpoint, Qdrant local và `fastembed` BM25 trên máy triển khai.
- Backend weather/web thật; hai tool này vẫn dùng mock.

Không paper nào được ghi là reproduced. Mức fidelity chính xác nằm tại [paper implementation matrix](../paper_implementation_matrix.md).
