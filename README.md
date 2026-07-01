# Car Agent Function Calling

Hệ thống trợ lý ảo xe hơi sử dụng LangGraph và NVIDIA NIM để xử lý hội thoại, tự động gọi công cụ (tool calling), xác thực tham số và thực thi thông qua mô hình kiến trúc Registry - Validator - Executor.

## Luồng Runtime

Sơ đồ hoạt động của hệ thống khi xử lý một yêu cầu từ người dùng:

```mermaid
flowchart TD
    A[Input Guard] -->|Hợp lệ| B[Đọc Bộ Nhớ Mem0]
    A -->|Bị chặn| Z[Kết thúc]
    B --> C[Phân Loại Intent & Chọn Tool]
    C -->|Trả lời trực tiếp| D[Agent]
    C -->|Yêu cầu làm rõ| E[Hỏi lại người dùng]
    C -->|Không hỗ trợ| F[Unsupported]
    C -->|Gọi Tool| D
    D -->|Yêu cầu gọi tool| H[Xác nhận HITL]
    D -->|Câu trả lời cuối cùng| I[Output Guard]
    H -->|Được duyệt| J[Executor]
    H -->|Bị từ chối/Chặn| I
    J --> K[Tinh chỉnh Refinement]
    K -->|Thử lại| D
    K -->|Hỏi lại người dùng| E
    K -->|Hoàn thành| I
    E --> I
    F --> I
    I --> L[Ghi Bộ Nhớ Mem0]
    L --> Z
```

Bước ra quyết định (Decision step) sẽ phân tích ý định của người dùng và trả về hướng xử lý cùng danh sách các công cụ cần thiết trong cùng một lượt gọi mô hình. Agent chỉ nhận schema của các công cụ đã được chọn trước đó. Tên công cụ nằm ngoài Registry sẽ bị Pydantic từ chối để đảm bảo tính an toàn.

## Danh Mục Công Cụ (Tools)

Hệ thống đăng ký 20 công cụ (tools) được chia thành các nhóm chức năng chính:

| Nhóm chức năng | Tên công cụ |
|---|---|
| Điều khiển xe (Vehicle) | `battery_soc`, `climate_control`, `seat_control`, `body_control`, `light_control`, `display_control`, `drive_system`, `comfort_control`, `media_control` |
| Bản đồ & Dẫn đường (Navigation) | `navigation_route_planner`, `navigation_poi_searcher`, `traffic_monitor`, `navigation_map_view`, `saved_locations_manager` |
| Tra cứu thông tin (Information) | `weather_assistant`, `web_search`, `vehicle_troubleshooter_kb` |
| An toàn & Tiện ích sạc (Safety & Charging) | `charging_reservation_system`, `valet_guardian`, `emergency_sos_trigger` |

Lưu ý: Các công cụ `weather_assistant` và `web_search` hiện đang hoạt động ở chế độ giả lập (mock backend). Hệ thống không hỗ trợ các tính năng nhà thông minh (smart-home) hoặc liên lạc (communication).

## An Toàn và Xác Thực (Safety & Validation)

- Định nghĩa Schema: Toàn bộ 20 công cụ được xây dựng schema chặt chẽ bằng Pydantic. Các tham số thừa hoặc không đúng kiểu dữ liệu sẽ bị loại bỏ ngay tại lớp Validator.
- Xác nhận người dùng (Human-In-The-Loop): Các hành động có độ rủi ro cao như kích hoạt SOS, thay đổi trạng thái bảo vệ (valet mode), hoặc đặt lịch/hủy lịch sạc bắt buộc phải qua bước xác nhận thủ công bằng cơ chế Interrupt của LangGraph.
- Xử lý lỗi và Refinement: Các trường hợp lỗi kết nối hoặc quá thời gian phản hồi (timeout) sẽ được tự động thử lại trong lớp Executor. Lỗi tham số được chuyển hướng sang luồng tinh chỉnh hoặc gửi câu hỏi làm rõ đến người dùng.
- Kiểm duyệt nội dung (Moderation): Sử dụng Llama Guard thông qua NVIDIA NIM cho cả đầu vào (input) và đầu ra (output). Nếu hệ thống kiểm duyệt phát hiện nội dung không an toàn, các yêu cầu thay đổi trạng thái hệ thống sẽ bị chặn.
- Lưu trữ bộ nhớ: Tích hợp thư viện Mem0 lưu trữ dữ liệu dạng vector tại cơ sở dữ liệu Qdrant cục bộ, hỗ trợ tìm kiếm kết hợp BM25 thông qua thư viện `fastembed` và phân tách dữ liệu riêng biệt theo từng `driver_id`.

## Hướng Dẫn Cài Đặt Chi Tiết

### Yêu Cầu Hệ Thống
- Python: Phiên bản 3.10 trở lên.
- Node.js & npm: Cần thiết nếu chạy giao diện web (Next.js).

### Các Bước Cài Đặt

1. Cài đặt các thư viện Python:
   ```powershell
   python -m pip install -r requirements.txt
   ```

2. Tạo tệp cấu hình môi trường từ tệp mẫu:
   ```powershell
   Copy-Item .env.example .env
   ```

3. Cấu hình các biến môi trường trong tệp `.env`:
   ```env
   NVIDIA_API_KEY=nvapi-...
   OPENAI_API_KEY=
   OPENAI_BASE_URL=https://integrate.api.nvidia.com/v1
   MODEL_NAME=openai/gpt-oss-120b
   DECISION_MODEL_NAME=openai/gpt-oss-120b
   GUARD_MODEL_NAME=openai/gpt-oss-120b
   EMBEDDING_MODEL_NAME=nvidia/nv-embedqa-e5-v5
   
   # Cấu hình Mem0 (Mặc định có thể để false nếu chưa chạy Qdrant)
   MEM0_ENABLED=false
   MEM0_DIR=.memory/mem0_config
   MEM0_VECTOR_STORE=qdrant
   MEM0_STORE_PATH=.memory/qdrant
   MEM0_COLLECTION=car_agent_memory
   MEM0_EMBEDDING_DIMS=1024
   ```
   Nếu các khóa API chuyên dụng (`DECISION_MODEL_API_KEY`, `GUARD_MODEL_API_KEY`, `EMBEDDING_MODEL_API_KEY`) để trống, hệ thống sẽ tự động chuyển sang sử dụng khóa `MODEL_API_KEY`, sau đó là `NVIDIA_API_KEY` hoặc `OPENAI_API_KEY`.

4. Cài đặt môi trường giao diện người dùng:
   Di chuyển vào thư mục frontend và cài đặt dependencies:
   ```powershell
   cd frontend
   npm install
   ```

## Hướng Dẫn Chạy Dự Án

### 1. Chạy Giao Diện Dòng Lệnh (CLI)
Hỗ trợ tương tác trực tiếp với trợ lý ảo ngay trên cửa sổ terminal:
```powershell
python src/main.py
```
Để chạy kịch bản hội thoại tự động để kiểm tra:
```powershell
python src/main.py --auto
```
Lưu ý: Chế độ tự động `--auto` sẽ bỏ qua việc chờ xác nhận thủ công từ người dùng đối với các hành động rủi ro.

### 2. Khởi Chạy Backend API (FastAPI)
Chạy dịch vụ web backend, mặc định lắng nghe tại cổng 8000:
```powershell
python -m uvicorn src.api:app --host 0.0.0.0 --port 8000 --reload
```
Để kiểm tra danh sách công cụ đã đăng ký thông qua API:
```powershell
Invoke-RestMethod http://localhost:8000/api/tools
```

### 3. Khởi Chạy Frontend (Next.js)
Mở một cửa sổ terminal mới, di chuyển vào thư mục frontend và chạy môi trường phát triển:
```powershell
cd frontend
npm run dev
```
Giao diện người dùng sẽ khả dụng tại địa chỉ `http://localhost:3000`. 
Nếu FastAPI backend chạy ở địa chỉ hoặc cổng khác cổng 8000 mặc định, cần chỉ định biến môi trường trước khi chạy frontend:
```powershell
$env:NEXT_PUBLIC_AGENT_API_BASE="http://localhost:8000"
npm run dev
```

## Hướng Dẫn Khắc Phục Sự Cố (Troubleshooting)

### 1. Lỗi xác thực mô hình / Lỗi API Key
- **Hiện tượng**: Lỗi trả về liên quan đến `Authentication Error` hoặc không nhận diện được mô hình khi gọi NVIDIA NIM API.
- **Khắc phục**: 
  - Kiểm tra xem tệp `.env` đã được điền chính xác biến `NVIDIA_API_KEY` chưa.
  - Đảm bảo định dạng khóa bắt đầu bằng tiền tố `nvapi-`.
  - Nếu kết nối bị từ chối hoặc lỗi timeout, kiểm tra kết nối mạng và đảm bảo địa chỉ `OPENAI_BASE_URL` hoặc `MODEL_BASE_URL` được cấu hình đúng về cổng dịch vụ của NVIDIA.

### 2. Lỗi liên quan đến bộ nhớ Mem0 và cơ sở dữ liệu Qdrant
- **Hiện tượng**: Lỗi khi khởi chạy hệ thống thông báo thiếu thư viện hoặc lỗi khởi tạo vector store.
- **Khắc phục**:
  - Chuyển cấu hình `MEM0_ENABLED=false` trong tệp `.env` để chạy hệ thống ở chế độ không lưu trữ bộ nhớ dài hạn, giúp cô lập lỗi.
  - Nếu muốn dùng Mem0, hãy đảm bảo đã cài đặt đầy đủ các gói hỗ trợ trong file `requirements.txt`. Trên Windows, nếu trình biên dịch C++ bị thiếu khi build các gói C-extension của fastembed, hãy cài đặt Visual Studio Build Tools trước khi cài đặt lại packages.

### 3. Lỗi không kết nối được giữa Frontend và Backend
- **Hiện tượng**: Giao diện Next.js hiển thị lỗi kết nối hoặc không gửi được câu hỏi sang API Backend.
- **Khắc phục**:
  - Đảm bảo FastAPI API service đã được khởi chạy hoàn tất tại cổng 8000.
  - Kiểm tra cài đặt CORS của backend hoặc cấu hình biến môi trường `$env:NEXT_PUBLIC_AGENT_API_BASE` trên Windows PowerShell đúng với địa chỉ IP/port của backend trước khi chạy lệnh khởi động frontend.

### 4. Lỗi không tìm thấy module khi chạy lệnh Python
- **Hiện tượng**: Lỗi `ModuleNotFoundError: No module named 'src'`.
- **Khắc phục**:
  - Luôn đảm bảo bạn đang đứng ở thư mục gốc của dự án (`car-agent-function-call`) khi thực thi lệnh.
  - Thực thi lệnh thông qua cờ `-m` của python (ví dụ: `python -m uvicorn src.api:app`).
  - Nếu vẫn gặp lỗi, thêm thư mục hiện tại vào biến môi trường hệ thống: `$env:PYTHONPATH="."`.

## Kiểm Thử Hệ Thống

Để chạy toàn bộ các bài kiểm thử tự động (Unit Test):
```powershell
python -m unittest discover -s tests -v
python -m compileall -q src tests
```
Các kịch bản kiểm thử sử dụng cơ chế Mock Models để thay thế cuộc gọi LLM thực tế, không yêu cầu cấu hình API Key khi chạy.

## Quy Trình Sinh Dữ Liệu Giả Lập

### 1. Sinh Dữ Liệu Môi Trường (Mock Data)
Dữ liệu môi trường được lưu tại `tests/fixtures/mock_data/`. Để sinh lại toàn bộ dữ liệu giả lập cho các công cụ:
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
Để kiểm tra tính hợp lệ của định dạng dữ liệu giả lập:
```powershell
python -m pytest tests/test_mock_data_format.py
```

### 2. Sinh Nhiệm Vụ Giả Lập (Synthetic Tasks)
Sinh dữ liệu kiểm tra bao phủ 20 công cụ theo nhiều kịch bản:
```powershell
python scripts/generate_synthetic_tasks.py --mode all
```
Để kiểm tra tính hợp lệ của các nhiệm vụ giả lập đã sinh:
```powershell
python -m pytest tests/test_synthetic_tasks_format.py
```

### 3. Đánh Giá Hiệu Năng (Evaluation)
Đánh giá mức độ vượt qua các bài kiểm định của mô hình dựa trên các Suite đã sinh:
```powershell
python scripts/evaluate_tasks.py --suite all --trials 3
```

## Ánh Xạ Nghiên Cứu (Paper Mapping)

Chi tiết ánh xạ giữa các phần lý thuyết của nghiên cứu và mã nguồn thực tế được trình bày cụ thể tại tệp tin [docs/paper_implementation_matrix.md](docs/paper_implementation_matrix.md).

## Bản Quyền & Giấy Phép
Dự án được phân phối dưới giấy phép MIT.
