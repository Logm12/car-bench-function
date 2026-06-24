# Ma trận triển khai theo paper

Tài liệu này phân biệt rõ phần tích hợp trực tiếp, phần điều chỉnh cho runtime và phần chỉ dùng làm tham khảo thiết kế. Commit được ghi nhận tại thời điểm rà soát ngày 2026-06-24.

| Paper | Phần được tham khảo | Artifact chính thức | Áp dụng trong dự án | Fidelity |
|---|---|---|---|---|
| [When2Call](https://arxiv.org/abs/2504.18851) | Bài toán quyết định gọi tool, hỏi lại hoặc từ chối khi tool không phù hợp | [NVIDIA/When2Call](https://github.com/NVIDIA/When2Call), `ecc8d42388e91ab37e7e737d48e16e8ecea3d1dc` | Decision Gate bốn lựa chọn, Selector enum và metric over/under-call | Runtime adaptation |
| [FunReason](https://arxiv.org/abs/2505.20192) | Self-refinement cho function calling | Chưa xác minh được official code repository từ paper | Phân loại lỗi và refinement có giới hạn trong graph | Runtime adaptation |
| [FunReason-MT](https://arxiv.org/abs/2510.24645) | Thiếu thông tin và function calling nhiều lượt | Chưa xác minh được official code repository từ paper | Pending intent, trường còn thiếu và hỏi lại người dùng | Runtime adaptation |
| [Mem0](https://arxiv.org/abs/2504.19413) | Pipeline trích xuất, lưu và truy xuất memory theo người dùng | [mem0ai/mem0](https://github.com/mem0ai/mem0), `6ddf1669f4f6ea408dca0b7f497af0cb8523cced` | Mem0 OSS, Chroma local, NIM LLM/embedding | Direct integration |
| [Llama Guard 3](https://arxiv.org/abs/2408.15190) | Safety taxonomy và kiểm duyệt hội thoại | [meta-llama/llama-models](https://github.com/meta-llama/llama-models), `0e0b8c519242d5833d8c11bffc1232b77ad7f301` | Adapter model guard qua NVIDIA NIM, input/output moderation | Direct integration |
| [xLAM](https://arxiv.org/abs/2409.03215) | Action contract, exact tool name và đánh giá tool use | [SalesforceAIResearch/xLAM](https://github.com/SalesforceAIResearch/xLAM), `a88aa3aeddbc2d7d6aa7a87687d1a085c34e2aec` | Pydantic schema, selector allowlist và eval single/multi-tool | Design reference |
| [CoALM](https://arxiv.org/abs/2502.08820) | Kết hợp hội thoại thường với hành vi agentic | Chưa xác minh được official code repository từ paper | Nhánh direct answer và tool calling dùng chung state | Design reference |
| [LLM Multi-Agent Systems Survey](https://arxiv.org/abs/2402.05120) | Phân tách trách nhiệm, state và quan sát hệ thống | Survey, không port code | Các node Guard, Decision, Selector, Agent, Confirmation, Executor và Memory độc lập | Architecture guidance |

## Quy tắc fidelity

- **Direct integration:** sử dụng SDK hoặc model API thật; unit test thay bằng test double để không cần mạng.
- **Runtime adaptation:** học task formulation hoặc inference behavior, không tuyên bố đã tái tạo training pipeline của paper.
- **Design reference:** chỉ dùng contract và cách đánh giá; không tải checkpoint hoặc fine-tune.
- **Architecture guidance:** áp dụng nguyên tắc thiết kế, không tạo multi-agent nếu chưa có nhu cầu vận hành.

## Phạm vi không triển khai

- Không chạy preference optimization của When2Call.
- Không reproduce training của FunReason, FunReason-MT, xLAM hoặc CoALM.
- Không tạo coordinator và specialist agents.
- Không gắn tên paper vào prompt để thay cho một implementation thực.
