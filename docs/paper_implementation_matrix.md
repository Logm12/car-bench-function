# Paper mapping

Tài liệu này ghi lại các paper đã dùng, phần artifact liên quan và phạm vi áp dụng trong dự án. Commit được ghi nhận tại thời điểm rà soát ngày 2026-06-25.

| Paper | Phần được tham khảo | Artifact chính thức | Áp dụng trong dự án | Phạm vi |
|---|---|---|---|---|
| [ReAct](https://arxiv.org/abs/2210.03629) | Vòng lặp agent kết hợp suy luận, hành động và quan sát từ tool | [react-lm.github.io](https://react-lm.github.io/) | Agent node nhận state, gọi tool qua allowlist và dùng tool feedback để tạo phản hồi | Runtime |
| [MRKL Systems](https://arxiv.org/abs/2205.00445) | Kiến trúc module hóa giữa LLM, router và công cụ ngoài | Paper kiến trúc | Guard, Memory, Decision, Agent, Confirmation, Executor và Refinement là các node độc lập | Architecture |
| [Self-Refine](https://arxiv.org/abs/2303.17651) | Refinement ở test-time bằng feedback | [madaan/self-refine](https://github.com/madaan/self-refine) | Bounded refinement khi tool trả lỗi schema, thiếu tham số hoặc cần thử lại | Runtime |
| [When2Call](https://arxiv.org/abs/2504.18851) | Quyết định gọi tool, hỏi lại hoặc từ chối khi tool không phù hợp | [NVIDIA/When2Call](https://github.com/NVIDIA/When2Call), `ecc8d42388e91ab37e7e737d48e16e8ecea3d1dc` | Decision step bốn lựa chọn, selected tools và metric over/under-call | Runtime |
| [Llama Guard 3](https://arxiv.org/abs/2408.15190) | Safety taxonomy và kiểm duyệt hội thoại | [meta-llama/llama-models](https://github.com/meta-llama/llama-models), `0e0b8c519242d5833d8c11bffc1232b77ad7f301` | Adapter model guard qua NVIDIA NIM, input/output moderation | Direct integration |
| [Mem0](https://arxiv.org/abs/2504.19413) | Pipeline trích xuất, lưu và truy xuất memory theo người dùng | [mem0ai/mem0](https://github.com/mem0ai/mem0), `6ddf1669f4f6ea408dca0b7f497af0cb8523cced` | Mem0 OSS, Qdrant local hybrid search, NIM LLM/embedding và tách `driver_id` | Direct integration |
| [ToolSword](https://arxiv.org/abs/2402.10753) | Taxonomy rủi ro tool learning ở input, execution và output stage | [Junjie-Ye/ToolSword](https://github.com/Junjie-Ye/ToolSword) | Bổ sung cách đọc rủi ro cho prompt injection, risky tool cues, harmful feedback và guard fail-closed | Tham khảo thiết kế |

## Quy ước phạm vi

- **Direct integration:** sử dụng SDK hoặc model API thật; unit test dùng test double để không cần mạng.
- **Runtime:** áp dụng vào luồng inference/runtime của agent.
- **Tham khảo thiết kế:** dùng taxonomy, contract hoặc cách đánh giá.
- **Architecture:** dùng làm khung tổ chức module.

## Phạm vi không triển khai

- Tối ưu theo dữ liệu ưu tiên của When2Call.
- Huấn luyện lại model theo ReAct, MRKL, Self-Refine, ToolSword hoặc paper khác trong matrix.
- Dataset, benchmark leaderboard hoặc checkpoint gốc của paper.
- Không dùng tên paper trong prompt để thay cho implementation.
