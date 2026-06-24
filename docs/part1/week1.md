# Tuần 1: Kiến trúc Agent và phạm vi hành vi

Agent được giữ ở dạng single-agent nhưng tách thành các node độc lập: Guard, Memory, Decision, Selector, Agent, Confirmation, Executor và Refinement. Cách tách này giúp cô lập state, quan sát lỗi và kiểm thử từng trách nhiệm mà không cần coordinator/sub-agent.

## Bốn kết quả quyết định

- `CALL_TOOLS`: cần một hoặc nhiều tool có sẵn.
- `ANSWER_DIRECTLY`: hội thoại không cần tool.
- `ASK_FOLLOW_UP`: yêu cầu thiếu dữ liệu hoặc có nhiều cách hiểu.
- `CANNOT_ANSWER_WITH_AVAILABLE_TOOLS`: Registry không có năng lực phù hợp.

## Paper liên quan

- [xLAM](https://arxiv.org/abs/2409.03215) là design reference cho action contract và exact tool name. Dự án không chạy hoặc fine-tune checkpoint xLAM.
- [LLM Multi-Agent Systems Survey](https://arxiv.org/abs/2402.05120) chỉ cung cấp architecture guidance. Dự án không tuyên bố triển khai multi-agent.

Chi tiết fidelity: [paper implementation matrix](../paper_implementation_matrix.md).
