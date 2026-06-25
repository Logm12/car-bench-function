# Tuần 2: Prompt, state và memory

`AgentState` lưu message history, decision, selected tools, pending intent, confirmation, refinement count, `driver_id` và `thread_id`. Lịch sử ngắn hạn được giới hạn bởi `MESSAGE_HISTORY_LIMIT`.

## Mem0

`MemoryService` tích hợp Mem0 OSS:

- Vector lưu trong Qdrant local với dense vector và BM25 sparse vector qua `fastembed`.
- Memory được phân tách theo `driver_id`.
- LLM trích xuất và embedding gọi NVIDIA NIM.
- PIN, API key và dữ liệu y tế không được ghi vào memory.

Mem0 được bật bằng `MEM0_ENABLED=true`. Unit test dùng backend giả và không cần mạng.

## ReAct và MRKL

[ReAct](https://arxiv.org/abs/2210.03629) và [MRKL Systems](https://arxiv.org/abs/2205.00445) được dùng làm reference cho việc thống nhất hội thoại trực tiếp, memory context và tool calling trong cùng graph runtime. Dự án không train hoặc fine-tune theo các paper này.
