# Tuần 1: Kiến trúc Agent và phạm vi hành vi

Agent được giữ ở dạng single-agent nhưng tách thành các node độc lập: Guard, Memory, Decision, Selector, Agent, Confirmation, Executor và Refinement. Cách tách này giúp cô lập state, quan sát lỗi và kiểm thử từng trách nhiệm mà không cần coordinator/sub-agent.

## Bốn kết quả quyết định

- `CALL_TOOLS`: cần một hoặc nhiều tool có sẵn.
- `ANSWER_DIRECTLY`: hội thoại không cần tool.
- `ASK_FOLLOW_UP`: yêu cầu thiếu dữ liệu hoặc có nhiều cách hiểu.
- `CANNOT_ANSWER_WITH_AVAILABLE_TOOLS`: Registry không có năng lực phù hợp.

## Paper liên quan

- [MRKL Systems](https://arxiv.org/abs/2205.00445) là architecture guidance cho cách tách LLM khỏi các module tool, guard, memory và executor.
- [ReAct](https://arxiv.org/abs/2210.03629) là runtime reference cho vòng lặp agent quan sát state, gọi tool và dùng kết quả tool để trả lời.

Chi tiết fidelity: [paper implementation matrix](../paper_implementation_matrix.md).
