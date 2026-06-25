# Tuần 4: Validation và bounded refinement

## Hai loại retry

- Transport retry nằm trong Executor, dùng exponential backoff cho `RecoverableError`.
- Agentic refinement nằm trong node riêng, dùng cho arguments sai schema hoặc sai giới hạn.

Refinement tối đa `MAX_REFINEMENT_ATTEMPTS` và giữ nguyên selected-tool allowlist. Thiếu trường bắt buộc chuyển sang clarification; tên tool sai quay lại Decision Gate.

## Paper liên quan

[Self-Refine](https://arxiv.org/abs/2303.17651) được dùng làm tham khảo cho refinement bằng feedback ở test-time. Code hiện tại là runtime adaptation của error-feedback loop; không tuyên bố tái tạo dữ liệu hoặc phương pháp huấn luyện của paper.
