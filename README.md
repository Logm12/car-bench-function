# Car Agent Function Calling

Trợ lý xe hơi dùng LangGraph và NVIDIA NIM để quyết định khi nào cần tool, chọn đúng tool, xác thực tham số và thực thi qua lớp Registry - Validator - Executor.

## Luồng runtime

```mermaid
flowchart TD
    A[Input Guard] -->|safe| B[Mem0 Read]
    A -->|blocked| Z[END]
    B --> C[When2Call Decision]
    C -->|ANSWER_DIRECTLY| D[Agent]
    C -->|ASK_FOLLOW_UP| E[Clarification]
    C -->|CANNOT_ANSWER_WITH_AVAILABLE_TOOLS| F[Unsupported]
    C -->|CALL_TOOLS| G[Constrained Selector]
    G -->|selected| D
    G -->|ambiguous| E
    G -->|no match| F
    D -->|tool calls| H[HITL Confirmation]
    D -->|final answer| I[Output Guard]
    H -->|approved| J[Executor]
    H -->|rejected or blocked| I
    J --> K[Refinement]
    K -->|retry| D
    K -->|ask follow-up| E
    K -->|done| I
    E --> I
    F --> I
    I --> L[Mem0 Write]
    L --> Z
```

Decision Gate và Tool Selector là hai model call riêng. Chỉ schema của các tool được Selector chọn mới được truyền vào `bind_tools`; tên tool ngoài Registry bị Pydantic từ chối.

## Danh mục tool

Runtime đăng ký đúng 19 tool:

| Nhóm | Tool |
|---|---|
| Vehicle | `climate_control`, `seat_control`, `body_control`, `light_control`, `display_control`, `drive_system`, `comfort_control`, `media_control` |
| Navigation | `navigation_route_planner`, `navigation_poi_searcher`, `traffic_monitor`, `navigation_map_view`, `saved_locations_manager` |
| Information | `weather_assistant`, `web_search`, `vehicle_troubleshooter_kb` |
| Safety and charging | `charging_reservation_system`, `valet_guardian`, `emergency_sos_trigger` |

`weather_assistant` và `web_search` hiện dùng backend mock. Dự án không đăng ký tool smart-home hoặc communication.

## Safety và validation

- Pydantic là nguồn schema của 19 tool built-in; tham số thừa bị từ chối.
- SOS, valet activate/deactivate và charging reserve/cancel bắt buộc xác nhận bằng LangGraph interrupt.
- Timeout được retry trong Executor; lỗi tham số được chuyển sang refinement hoặc hỏi lại.
- Llama Guard chạy qua NVIDIA NIM cho input/output moderation. Nếu guard lỗi, tool thay đổi trạng thái không được chạy.
- Mem0 OSS lưu vector trong Qdrant local, hỗ trợ BM25 qua `fastembed` và tách dữ liệu theo `driver_id`.

## Cài đặt

Yêu cầu Python 3.10 trở lên. Nếu chạy giao diện web, cần thêm Node.js và npm.

```powershell
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Cấu hình tối thiểu:

```env
NVIDIA_API_KEY=nvapi-...
OPENAI_API_KEY=
OPENAI_BASE_URL=https://integrate.api.nvidia.com/v1
MODEL_NAME=openai/gpt-oss-120b
DECISION_MODEL_NAME=openai/gpt-oss-120b
SELECTOR_MODEL_NAME=openai/gpt-oss-120b
GUARD_MODEL_NAME=openai/gpt-oss-120b
EMBEDDING_MODEL_NAME=nvidia/nv-embedqa-e5-v5
MODEL_API_KEY=
DECISION_MODEL_API_KEY=
SELECTOR_MODEL_API_KEY=
GUARD_MODEL_API_KEY=
EMBEDDING_MODEL_API_KEY=
MODEL_BASE_URL=
DECISION_MODEL_BASE_URL=
SELECTOR_MODEL_BASE_URL=
GUARD_MODEL_BASE_URL=
EMBEDDING_MODEL_BASE_URL=
MEM0_ENABLED=true
MEM0_DIR=.memory/mem0_config
MEM0_VECTOR_STORE=qdrant
MEM0_STORE_PATH=.memory/qdrant
MEM0_COLLECTION=car_agent_memory
MEM0_EMBEDDING_DIMS=1024
```

`DECISION_MODEL_API_KEY`, `SELECTOR_MODEL_API_KEY`, `GUARD_MODEL_API_KEY` và
`EMBEDDING_MODEL_API_KEY` được ưu tiên cho từng role. Nếu bỏ trống, runtime
fallback về `MODEL_API_KEY`, rồi `NVIDIA_API_KEY` hoặc `OPENAI_API_KEY`.
Các biến `*_BASE_URL` cũng fallback tương tự về `MODEL_BASE_URL` rồi
`OPENAI_BASE_URL`.

## Chạy project

### Chạy CLI

Chạy hội thoại trực tiếp trong terminal:

```powershell
python src/main.py
```

Chạy kịch bản demo tự động:

```powershell
python src/main.py --auto
```

CLI sẽ yêu cầu xác nhận trước các tool có rủi ro. Chế độ `--auto` không tự phê duyệt các hành động này.

### Chạy backend API

Backend FastAPI mặc định chạy ở `http://localhost:8000`:

```powershell
python -m uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```

Kiểm tra danh sách tool:

```powershell
Invoke-RestMethod http://localhost:8000/api/tools
```

### Chạy frontend

Mở terminal khác và chạy Next.js frontend:

```powershell
Set-Location frontend
npm install
npm run dev
```

Mở `http://localhost:3000`. Frontend mặc định gọi backend ở `http://localhost:8000`. Nếu backend chạy ở địa chỉ khác, cấu hình:

```powershell
$env:NEXT_PUBLIC_AGENT_API_BASE="http://localhost:8000"
npm run dev
```

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
python -m compileall -q src tests
```

Unit test dùng model doubles, không cần API key. Các case đánh giá model nằm trong `tests/fixtures/real_model_cases.json`; metric gồm decision accuracy, over-call, under-call và tool-selection precision/recall.

## Sinh synthetic tasks

Generator sinh task theo registry/schema hiện tại, bao phủ toàn bộ 20 tool, có cả single-tool lẫn multi-tool cases, và có suite riêng cho guardrails. Mặc định script chạy deterministic, không cần API key; thêm `--use-llm` nếu muốn dùng NVIDIA NIM để paraphrase `simulated_input`.

Chạy base trước:

```powershell
python scripts/generate_synthetic_tasks.py --mode base
```

Sau đó sinh hallucination, disambiguation và guardrail:

```powershell
python scripts/generate_synthetic_tasks.py --mode hallucination
python scripts/generate_synthetic_tasks.py --mode disambiguation
python scripts/generate_synthetic_tasks.py --mode guardrail
```

Hoặc sinh cả bốn bộ theo đúng thứ tự base -> hallucination -> disambiguation -> guardrail:

```powershell
python scripts/generate_synthetic_tasks.py --mode all
```

Output:

- `tests/fixtures/tasks/base_test.jsonl`
- `tests/fixtures/tasks/hallucination_test.jsonl`
- `tests/fixtures/tasks/disambiguation_test.jsonl`
- `tests/fixtures/tasks/guardrail_test.jsonl`

Verify task format và schema tool:

```powershell
python -m pytest tests/test_synthetic_tasks_format.py
```

## Paper mapping

Chi tiết artifact, commit và mức fidelity nằm tại [docs/paper_implementation_matrix.md](docs/paper_implementation_matrix.md). Dự án chỉ áp dụng runtime behavior liên quan; không fine-tune hoặc tuyên bố reproduce training của các paper.
