# Tuần 5: E2E, parallel calls và evaluation

Unit test dùng fake structured LLM, fake guard và fake memory nên chạy không cần API key.

Các nhóm test chính:

- Bốn lựa chọn When2Call và fallback khi output sai.
- Selector single/multi-tool và tên tool hallucinated.
- Pydantic validation, conditional fields và business errors.
- LangGraph interrupt/resume cho tool rủi ro.
- Mem0 isolation và sensitive-data filtering.
- Guard model fail-closed.

`tests/fixtures/real_model_cases.json` bao phủ chit-chat, car knowledge, single-tool, multi-tool, clarification và unsupported request. Metric gồm decision accuracy, over-call, under-call, clarification, unsupported và tool-selection precision/recall/exact-match.

[ReAct](https://arxiv.org/abs/2210.03629) và [ToolSword](https://arxiv.org/abs/2402.10753) là reference cho eval kết hợp conversational, agentic behavior và rủi ro tool-use safety.
