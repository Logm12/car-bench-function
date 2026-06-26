# Car Agent Function Calling

Trợ lý xe hơi dùng LangGraph và NVIDIA NIM để xử lý hội thoại, gọi tool, xác thực tham số và thực thi qua lớp Registry - Validator - Executor.

## Luồng runtime

```mermaid
flowchart TD
    A[Input Guard] -->|safe| B[Mem0 Read]
    A -->|blocked| Z[END]
    B --> C[Decision + Tool Selection]
    C -->|ANSWER_DIRECTLY| D[Agent]
    C -->|ASK_FOLLOW_UP| E[Clarification]
    C -->|CANNOT_ANSWER_WITH_AVAILABLE_TOOLS| F[Unsupported]
    C -->|CALL_TOOLS| D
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

Decision step trả về hướng xử lý và danh sách tool cần dùng trong cùng một model call. Agent chỉ nhận schema của các tool đã được chọn; tên tool ngoài Registry bị Pydantic từ chối.

## Danh mục tool

Runtime đăng ký đúng 20 tool:

| Nhóm | Tool |
|---|---|
| Vehicle | `battery_soc`, `climate_control`, `seat_control`, `body_control`, `light_control`, `display_control`, `drive_system`, `comfort_control`, `media_control` |
| Navigation | `navigation_route_planner`, `navigation_poi_searcher`, `traffic_monitor`, `navigation_map_view`, `saved_locations_manager` |
| Information | `weather_assistant`, `web_search`, `vehicle_troubleshooter_kb` |
| Safety and charging | `charging_reservation_system`, `valet_guardian`, `emergency_sos_trigger` |

`weather_assistant` và `web_search` hiện dùng backend mock. Dự án không đăng ký tool smart-home hoặc communication.

## Safety và validation

- Pydantic là nguồn schema của 20 tool built-in; tham số thừa bị từ chối.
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
GUARD_MODEL_NAME=openai/gpt-oss-120b
EMBEDDING_MODEL_NAME=nvidia/nv-embedqa-e5-v5
MODEL_API_KEY=
DECISION_MODEL_API_KEY=
GUARD_MODEL_API_KEY=
EMBEDDING_MODEL_API_KEY=
MODEL_BASE_URL=
DECISION_MODEL_BASE_URL=
GUARD_MODEL_BASE_URL=
EMBEDDING_MODEL_BASE_URL=
MEM0_ENABLED=true
MEM0_DIR=.memory/mem0_config
MEM0_VECTOR_STORE=qdrant
MEM0_STORE_PATH=.memory/qdrant
MEM0_COLLECTION=car_agent_memory
MEM0_EMBEDDING_DIMS=1024
```

`DECISION_MODEL_API_KEY`, `GUARD_MODEL_API_KEY` và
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

## Sinh mock data

Mock data nằm trong `tests/fixtures/mock_data/`. Các file JSONL mô tả dữ liệu môi trường cho tool: weather, POI, media, charging station, saved places, troubleshooting KB, emergency contacts và vehicle state.

Các script generator nằm trong `scripts/generate_mock_data/`. Những script dùng LLM cần `.env` có `NVIDIA_API_KEY` và package `tqdm`:

```powershell
python scripts/generate_mock_data/gen_weather.py
python scripts/generate_mock_data/gen_pois.py
python scripts/generate_mock_data/gen_saved_places.py
python scripts/generate_mock_data/gen_locations.py
python scripts/generate_mock_data/gen_music.py
python scripts/generate_mock_data/gen_charging_stations.py
python scripts/generate_mock_data/gen_emergency_contacts.py
python scripts/generate_mock_data/gen_troubleshoot_kb.py
python scripts/generate_mock_data/gen_vehicle_state.py
```

Output chính:

- `tests/fixtures/mock_data/information/weather.jsonl`
- `tests/fixtures/mock_data/navigation/pois.jsonl`
- `tests/fixtures/mock_data/navigation/saved_places.jsonl`
- `tests/fixtures/mock_data/navigation/locations.jsonl`
- `tests/fixtures/mock_data/multimedia/music.jsonl`
- `tests/fixtures/mock_data/vehicle/charging_stations.jsonl`
- `tests/fixtures/mock_data/vehicle/emergency_contacts.jsonl`
- `tests/fixtures/mock_data/vehicle/troubleshoot_kb.jsonl`
- `tests/fixtures/mock_data/vehicle/vehicle_state.jsonl`

Verify format mock data sau khi sinh:

```powershell
python -m pytest tests/test_mock_data_format.py
```

## Sinh synthetic tasks

Generator sinh task theo registry/schema hiện tại. Mỗi task có `task_id`, `task_type`, `persona`, `instruction`, `context_init_config`, `actions` và `simulated_input`; hallucination có thêm `removed_part`. Bộ task bao phủ 20 tool, gồm single-tool, multi-tool, disambiguation, hallucination và guardrail cases. Mặc định script chạy deterministic, không cần API key; thêm `--use-llm` nếu muốn dùng NVIDIA NIM để paraphrase `simulated_input`.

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

## Eval synthetic tasks

Eval chạy trực tiếp trên các file trong `tests/fixtures/tasks/` và ghi raw predictions cùng summary vào `eval_outputs/tasks/`.

```powershell
python scripts/evaluate_tasks.py --suite all --trials 3
```

Metric chính là `pass^k` và `pass@k` theo kiểu CAR-bench: mỗi `task_id` được chạy `k` trials; `pass^k` yêu cầu task pass tất cả trials, còn `pass@k` chỉ cần pass ít nhất một trial. Các metric decision/tool/guardrail vẫn được ghi trong summary để debug.

Nếu muốn bỏ so khớp exact decision label nhưng vẫn chấm behavior của task:

```powershell
python scripts/evaluate_tasks.py --suite all --trials 3 --ignore-decision
```

Mode này vẫn lưu `expected_decision` và `actual_decision` trong raw predictions để debug, nhưng pass/fail dựa trên behavior: task gọi tool phải gọi đúng tool, task cần hỏi lại phải trả `clarification_required`, task hallucination/unsupported phải không execute tool và trả `unsupported`. Summary chính không tính `decision_pass_rate`; output mặc định nằm ở `eval_outputs/tasks_no_decision/`.

## Paper mapping

Chi tiết paper, artifact và phạm vi áp dụng nằm tại [docs/paper_implementation_matrix.md](docs/paper_implementation_matrix.md).
