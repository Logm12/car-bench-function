# Tuần 1: Kiến trúc Agent và phạm vi hành vi

Agent chạy theo dạng single-agent với các node riêng: Guard, Memory, Decision, Agent, Confirmation, Executor và Refinement.

## Bốn kết quả quyết định

- `CALL_TOOLS`: cần một hoặc nhiều tool có sẵn.
- `ANSWER_DIRECTLY`: hội thoại không cần tool.
- `ASK_FOLLOW_UP`: yêu cầu thiếu dữ liệu hoặc có nhiều cách hiểu.
- `CANNOT_ANSWER_WITH_AVAILABLE_TOOLS`: Registry không có năng lực phù hợp.

## Paper liên quan

- [MRKL Systems](https://arxiv.org/abs/2205.00445): kiến trúc module hóa giữa LLM, tool, guard, memory và executor.
- [ReAct](https://arxiv.org/abs/2210.03629): vòng lặp agent quan sát state, gọi tool và dùng kết quả tool để trả lời.

Chi tiết phạm vi: [paper implementation matrix](../paper_implementation_matrix.md).
