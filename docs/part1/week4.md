# Tuần 4: Multi-turn và Human-in-the-loop

## Clarification

Khi Decision Gate hoặc Validator phát hiện thiếu dữ liệu do người dùng quyết định, graph trả `clarification_required` và lưu `pending_intent`, tool ứng viên cùng trường còn thiếu. Lượt tiếp theo tiếp tục trên cùng `thread_id`.

## Human-in-the-loop

LangGraph `interrupt` dừng trước các hành động:

- `emergency_sos_trigger`.
- `valet_guardian` với `activate` hoặc `deactivate`.
- `charging_reservation_system` với `reserve` hoặc `cancel`.

Connector trả `confirmation_required`; `resume(approved, thread_id)` tiếp tục hoặc hủy toàn bộ batch đang chờ.

## Paper liên quan

[When2Call](https://arxiv.org/abs/2504.18851) cung cấp nhãn `ASK_FOLLOW_UP` cho request thiếu thông tin. [ReAct](https://arxiv.org/abs/2210.03629) cung cấp cách nhìn runtime cho vòng lặp user-state-tool-observation. Pending-state graph là runtime adaptation, không phải reproduction training pipeline.
