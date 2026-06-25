# Ma trận triển khai theo paper

Tài liệu này phân biệt rõ phần tích hợp trực tiếp, phần điều chỉnh cho runtime và phần chỉ dùng làm tham khảo thiết kế. Commit được ghi nhận tại thời điểm rà soát ngày 2026-06-25.

| Paper | Phần được tham khảo | Artifact chính thức | Áp dụng trong dự án | Fidelity |
|---|---|---|---|---|
| [ReAct](https://arxiv.org/abs/2210.03629) | Vòng lặp agent kết hợp suy luận, hành động và quan sát từ tool | [react-lm.github.io](https://react-lm.github.io/) | Agent node nhận state, gọi tool qua allowlist và dùng tool feedback để tạo phản hồi | Runtime adaptation |
| [MRKL Systems](https://arxiv.org/abs/2205.00445) | Kiến trúc module hóa giữa LLM, router và công cụ ngoài | Paper kiến trúc, không port code | Tách Guard, Memory, Decision, Selector, Agent, Confirmation, Executor và Refinement thành node độc lập | Architecture guidance |
| [Self-Refine](https://arxiv.org/abs/2303.17651) | Refinement ở test-time bằng feedback, không cần supervised training, RL hoặc fine-tuning | [madaan/self-refine](https://github.com/madaan/self-refine) | Bounded refinement khi tool trả lỗi schema, thiếu tham số hoặc cần thử lại | Runtime adaptation |
| [When2Call](https://arxiv.org/abs/2504.18851) | Bài toán quyết định gọi tool, hỏi lại hoặc từ chối khi tool không phù hợp | [NVIDIA/When2Call](https://github.com/NVIDIA/When2Call), `ecc8d42388e91ab37e7e737d48e16e8ecea3d1dc` | Decision Gate bốn lựa chọn, Selector enum và metric over/under-call | Runtime adaptation |
| [Llama Guard 3](https://arxiv.org/abs/2408.15190) | Safety taxonomy và kiểm duyệt hội thoại | [meta-llama/llama-models](https://github.com/meta-llama/llama-models), `0e0b8c519242d5833d8c11bffc1232b77ad7f301` | Adapter model guard qua NVIDIA NIM, input/output moderation | Direct integration |
| [Mem0](https://arxiv.org/abs/2504.19413) | Pipeline trích xuất, lưu và truy xuất memory theo người dùng | [mem0ai/mem0](https://github.com/mem0ai/mem0), `6ddf1669f4f6ea408dca0b7f497af0cb8523cced` | Mem0 OSS, Qdrant local hybrid search, NIM LLM/embedding và tách `driver_id` | Direct integration |
| [ToolSword](https://arxiv.org/abs/2402.10753) | Taxonomy rủi ro tool learning ở input, execution và output stage | [Junjie-Ye/ToolSword](https://github.com/Junjie-Ye/ToolSword) | Bổ sung cách đọc rủi ro cho prompt injection, risky tool cues, harmful feedback và guard fail-closed | Design reference |

## Quy tắc fidelity

- **Direct integration:** sử dụng SDK hoặc model API thật; unit test thay bằng test double để không cần mạng.
- **Runtime adaptation:** học task formulation hoặc inference behavior, không tuyên bố đã tái tạo training pipeline của paper.
- **Design reference:** chỉ dùng taxonomy, contract hoặc cách đánh giá; không tải checkpoint hoặc fine-tune.
- **Architecture guidance:** áp dụng nguyên tắc thiết kế, không tạo multi-agent nếu chưa có nhu cầu vận hành.

## Phạm vi không triển khai

- Không chạy preference optimization của When2Call.
- Không train hoặc fine-tune model theo ReAct, MRKL, Self-Refine, ToolSword hoặc bất kỳ paper nào trong matrix.
- Không reproduce dataset, benchmark leaderboard hoặc checkpoint của paper.
- Không gắn tên paper vào prompt để thay cho một implementation thực.
