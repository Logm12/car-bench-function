# Trạng thái triển khai

## Agent Layer

- [x] Input/output Guard adapter qua NVIDIA NIM.
- [x] When2Call Decision Gate và constrained Tool Selector.
- [x] Dynamic binding theo exact tool allowlist.
- [x] Self-Refine-style bounded refinement.
- [x] Pending intent và clarification nhiều lượt.
- [x] LangGraph HITL interrupt/resume.
- [x] Mem0 OSS adapter với Qdrant local hybrid search.
- [x] Connector trả trạng thái có cấu trúc.

## Tool Call Layer

- [x] Registry metadata và schema filtering.
- [x] Pydantic models cho 19 tool.
- [x] Conditional validation theo action.
- [x] Business-error normalization và timeout retry.
- [x] Parallel execution theo concurrency group.

## Verification

- [x] Unit test không cần mạng/API key.
- [x] HITL interrupt/resume test.
- [x] When2Call và tool-selection metrics.
- [ ] Integration test thật với model/key NVIDIA NIM.
- [ ] Kiểm thử Mem0 thật sau khi bật `MEM0_ENABLED=true`.
