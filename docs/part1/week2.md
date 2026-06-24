# Tuần 2: Prompt, state và memory

`AgentState` lưu message history, decision, selected tools, pending intent, confirmation, refinement count, `driver_id` và `thread_id`. Lịch sử ngắn hạn được giới hạn bởi `MESSAGE_HISTORY_LIMIT`.

## Mem0

`MemoryService` tích hợp Mem0 OSS:

- Vector lưu trong Chroma local.
- Memory được phân tách theo `driver_id`.
- LLM trích xuất và embedding gọi NVIDIA NIM.
- PIN, API key và dữ liệu y tế không được ghi vào memory.

Mem0 được bật bằng `MEM0_ENABLED=true`. Unit test dùng backend giả và không cần mạng.

## CoALM

[CoALM](https://arxiv.org/abs/2502.08820) được dùng làm design reference cho việc thống nhất hội thoại trực tiếp và tool calling trong cùng state. Dự án không reproduce training hoặc checkpoint CoALM.
