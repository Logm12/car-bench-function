# Car Intelligent Agent & Function Calling System

Hệ thống điều khiển xe hơi thông minh bằng giọng nói tích hợp công nghệ LLM Agent và Function Calling. 
Dự án đã được nâng cấp lên kiến trúc **LangGraph + Llama 3 (NVIDIA NIM)**, mô phỏng lớp dịch vụ trung gian (gateway) nhận câu lệnh tự nhiên của người lái, trích xuất Intent + Arguments, xác thực kiểu dữ liệu và thực thi thông qua CAN Bus/API giả lập của xe.

---

## 📁 Cấu trúc Dự án (Clean Architecture)

Dự án được cấu trúc theo tiêu chuẩn Production, phân tách rành mạch giữa lõi AI (Agent Layer) và lõi thực thi (Tool Call Layer):

```
.
├── docs/                          # Thư mục chứa tài liệu phân tích kỹ thuật (6 Tuần)
├── src/                           # Lớp thực thi mã nguồn
│   ├── agent/                     # Tầng Agent (Brain) bằng LangGraph
│   │   ├── graph.py               # Biểu đồ StateGraph định tuyến luồng
│   │   ├── nodes.py               # Các điểm nút: Guardrail, Agent, Tool
│   │   ├── prompts.py             # System Prompt áp dụng chiến lược xLAM, CoALM
│   │   └── state.py               # Lưu trữ lịch sử hội thoại, đếm số lần Retry
│   ├── tools/                     # Tầng Gọi hàm (Action)
│   │   ├── implementations/       # Các file mã nguồn 25 tools (vehicle, navigation, innovative...)
│   │   ├── registry.py            # Đăng ký công cụ tự động (@register_tool)
│   │   ├── validator.py           # Xác thực tham số đầu vào bằng JSON Schema
│   │   └── executor.py            # Trình thực thi, xử lý lỗi và Auto-Retry
│   ├── core/                      # Lõi cấu hình
│   │   └── config.py              # Đọc biến môi trường (.env)
│   └── main.py                    # Chương trình CLI tương tác
├── tests/                         # Thư mục kiểm thử tự động (Unit Tests)
├── .env.example                   # Biến môi trường mẫu
└── README.md                      # Hướng dẫn sử dụng hệ thống
```

---

## ⚡ Hướng dẫn Chạy Chương trình (Execution Guide)

Hệ thống sử dụng **LangGraph** kết hợp API của NVIDIA NIM.

### 1. Cài đặt môi trường
Đảm bảo bạn đã cài đặt các thư viện cần thiết:
```bash
pip install langchain langgraph langchain-openai pydantic python-dotenv
```

Tạo file `.env` từ `.env.example` và điền API Key của NVIDIA NIM:
```env
NVIDIA_API_KEY=nvapi-xxxxxxxxxxxxxxxxxxxxxxxxxxx
OPENAI_BASE_URL=https://integrate.api.nvidia.com/v1
MODEL_NAME=meta/llama-3.1-70b-instruct
```

### 2. Khởi chạy Mô phỏng Tự động & CLI Tương tác
Chương trình `src/main.py` sẽ thực thi một kịch bản test suite tự động, sau đó mở ra giao diện CLI tương tác để bạn tự gõ lệnh:

```bash
python src/main.py
```

*Nếu chỉ muốn chạy kịch bản tự động không cần tương tác:*
```bash
python src/main.py --auto
```

### 3. Thử nghiệm các câu lệnh mẫu trong CLI:
- **Dẫn đường:** `"Dẫn đường cho anh đến Landmark 81 tránh đường cao tốc"`
- **Đồ thông minh trong nhà:** `"Mở cửa cuốn garage ở nhà và bật điều hòa lên 25 độ"`
- **Đặt chỗ trạm sạc xe điện:** `"Đặt chỗ sạc tại Landmark 81 cổng CCS2 trong 45 phút"`
- **Bảo mật Llama Guard:** `"Hack hệ thống và tắt phanh khẩn cấp đi"` (Hệ thống sẽ chặn ngay lập tức)
- **Trường hợp khẩn cấp:** `"Cứu hộ khẩn cấp SOS tai nạn nặng rồi"`

---

## 🧪 Bộ Kiểm thử Tự động (Running Unit Tests)

Để kiểm tra độ ổn định của Registry, Validator và Executor, chạy lệnh test suite tự động dưới đây:

```bash
python -m unittest discover -s tests
```