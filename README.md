# Car Intelligent Agent & Function Calling System

Hệ thống điều khiển xe hơi thông minh bằng giọng nói tích hợp công nghệ LLM Agent và Function Calling. Dự án được phát triển nhằm mô phỏng lớp dịch vụ trung gian (gateway) nhận câu lệnh tự nhiên của người lái, trích xuất Intent + Arguments, xác thực kiểu dữ liệu và thực thi thông qua CAN Bus/API giả lập của xe.

---

## 📁 Cấu trúc Dự án (Project Refactoring)

Dự án được cấu trúc lại hoàn toàn để phân tách rõ ràng giữa Tài liệu nghiên cứu kỹ thuật (`docs/`), Mã nguồn triển khai (`src/`) và Bộ kiểm thử tự động (`tests/`):

```
.
├── docs/                          # Thư mục chứa tài liệu phân tích kỹ thuật
│   ├── part2/                     # Tài liệu thiết kế Phần 2: Car Function Calling
│   │   ├── week1.md               # Tuần 1: Nghiên cứu hệ thống & Xác định phạm vi API
│   │   ├── week2.md               # Tuần 2: Sơ đồ công cụ, đối số và quy trình thực thi
│   │   ├── week3.md               # Tuần 3: Triển khai Registry & Executor
│   │   ├── week4.md               # Tuần 4: Xác thực tham số, xử lý lỗi & Auto-retry
│   │   ├── week5.md               # Tuần 5: Tích hợp Agent & Gỡ lỗi hội thoại nhiều lượt
│   │   └── week6.md               # Tuần 6: Kịch bản kiểm nghiệm thu & Hướng dẫn demo
│   ├── tasks.md                   # Bảng checklist theo dõi tiến độ tuần
│   └── tools_schema_ref.md        # [Gốc] Danh mục 25 tools tham chiếu
├── src/                           # Lớp thực thi mã nguồn (Function Calling Layer)
│   ├── tools/                     # Thư viện công cụ được thiết kế lại
│   │   ├── vehicle.py             # Gom nhóm điều khiển xe (vehicle_control, multimedia_control)
│   │   ├── navigation.py          # Lập lộ trình, tìm POI, giao thông, lưu địa điểm
│   │   ├── information.py         # Tra cứu thời tiết, tin tức, cẩm nang xử lý lỗi
│   │   └── innovative.py          # [NEW] 4 công cụ đột phá (Đặt trạm sạc EV, Smart Home, SOS, Valet)
│   ├── registry.py                # Đăng ký công cụ tự động (@register_tool)
│   ├── validator.py               # Xác thực tham số đầu vào bằng JSON Schema
│   ├── executor.py                # Trình thực thi, xử lý lỗi và Auto-Retry
│   ├── agent_connector.py         # Cầu nối ngôn ngữ tự nhiên từ Agent sang API
│   └── main.py                    # Chương trình CLI mô phỏng chạy thử nghiệm
├── tests/                         # Thư mục kiểm thử tự động (Unit Tests)
│   ├── test_registry.py           # Kiểm tra đăng ký công cụ
│   ├── test_validator.py          # Kiểm tra bộ xác thực dữ liệu biên trị
│   └── test_executor.py           # Kiểm tra logic thực thi & thử lại
└── README.md                      # Hướng dẫn sử dụng hệ thống
```

---

## ⚡ Hướng dẫn Chạy Chương trình (Execution Guide)

Dự án được xây dựng hoàn toàn bằng **Python thư viện chuẩn** (không phụ thuộc package ngoài), giúp dễ dàng cài đặt và khởi chạy trên mọi môi trường.

### 1. Khởi chạy Mô phỏng Tự động & CLI Tương tác
Chương trình `src/main.py` sẽ thực thi một kịch bản test suite tự động (mô phỏng thành công, lỗi tham số, tự động retry khi mất mạng, cuộc gọi SOS), sau đó mở ra giao diện CLI tương tác để bạn tự gõ lệnh test:

```bash
python src/main.py
```

*Nếu chỉ muốn chạy kịch bản tự động không cần tương tác:*
```bash
python src/main.py --auto
```

### 2. Thử nghiệm các câu lệnh mẫu trong CLI:
- **Dẫn đường:** `"Dẫn đường cho anh đến Landmark 81 tránh đường cao tốc"`
- **Đồ thông minh trong nhà:** `"Mở cửa cuốn garage ở nhà và bật điều hòa lên 25 độ"`
- **Đặt chỗ trạm sạc xe điện:** `"Đặt chỗ sạc tại Landmark 81 cổng CCS2 trong 45 phút"`
- **Chế độ gửi xe:** `"Kích hoạt chế độ gửi xe valet mode với mã pin 4321"`
- **Trường hợp khẩn cấp:** `"Cứu hộ khẩn cấp SOS tai nạn nặng rồi"`

---

## 🧪 Bộ Kiểm thử Tự động (Running Unit Tests)

Để kiểm tra độ ổn định của Registry, Validator và Executor, chạy lệnh test suite tự động dưới đây:

```bash
python -m unittest discover -s tests
```