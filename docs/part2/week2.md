# Tuần 2: Thiết kế Sơ đồ Công cụ, Định dạng Đối số và Quy trình Thực thi

## 1. Thiết kế Sơ đồ Công cụ (Tool Schemas)

Dựa trên cấu trúc chuẩn OpenAPI/JSON Schema cho OpenAI/Gemini Function Calling, chúng tôi thiết kế lại các công cụ để Agent dễ dàng trích xuất chính xác tham số:

### 1.1. Công cụ mới: Hệ thống Đặt chỗ Trạm sạc (`charging_reservation_system`)
Hỗ trợ tìm kiếm trạm sạc xe điện, kiểm tra số lượng cổng sạc trống và đặt chỗ trước.

```json
{
  "type": "function",
  "function": {
    "name": "charging_reservation_system",
    "description": "Tìm kiếm trạm sạc EV, kiểm tra trạng thái đầu sạc trống và đặt chỗ trước tại trạm sạc.",
    "parameters": {
      "type": "object",
      "properties": {
        "action": {
          "type": "string",
          "enum": ["search", "check_status", "reserve", "cancel"],
          "description": "Hành động cần thực hiện"
        },
        "station_id": {
          "type": "string",
          "description": "ID trạm sạc (bắt buộc cho check_status và reserve)"
        },
        "connector_type": {
          "type": "string",
          "enum": ["CCS2", "CHAdeMO", "Type2", "Supercharger"],
          "description": "Loại đầu sạc yêu cầu"
        },
        "reservation_time": {
          "type": "string",
          "description": "Thời gian đặt chỗ trước (định dạng ISO 8601 hoặc 'now')"
        },
        "duration_min": {
          "type": "integer",
          "minimum": 15,
          "maximum": 180,
          "description": "Thời gian sạc dự kiến (phút)"
        }
      },
      "required": ["action"]
    }
  }
}
```

### 1.2. Công cụ mới: Điều khiển Nhà thông minh (`smart_home_gateway`)
Kết nối điều khiển các thiết bị IoT tại nhà từ xa thông qua tài khoản Smart Home liên kết.

```json
{
  "type": "function",
  "function": {
    "name": "smart_home_gateway",
    "description": "Điều khiển các thiết bị nhà thông minh (cửa cuốn garage, điều hòa nhà, đèn chiếu sáng, hệ thống báo động) từ xa.",
    "parameters": {
      "type": "object",
      "properties": {
        "device": {
          "type": "string",
          "enum": ["garage_door", "home_ac", "home_light", "security_system"],
          "description": "Thiết bị thông minh cần điều khiển"
        },
        "action": {
          "type": "string",
          "enum": ["open", "close", "turn_on", "turn_off", "set_value"],
          "description": "Hành động điều khiển"
        },
        "value": {
          "type": "string",
          "description": "Giá trị thiết lập (ví dụ: nhiệt độ điều hòa '25', trạng thái bật/tắt)"
        }
      },
      "required": ["device", "action"]
    }
  }
}
```

### 1.3. Công cụ mới: Giám hộ Gửi xe (`valet_guardian`)
Bảo vệ xe và dữ liệu cá nhân khi giao xe cho người lạ hoặc bảo vệ trông xe.

```json
{
  "type": "function",
  "function": {
    "name": "valet_guardian",
    "description": "Kích hoạt/Hủy chế độ gửi xe Valet Mode để giới hạn vận tốc xe, khóa hộc chứa đồ, khóa màn hình thông tin và theo dõi vùng an toàn.",
    "parameters": {
      "type": "object",
      "properties": {
        "action": {
          "type": "string",
          "enum": ["activate", "deactivate", "status"],
          "description": "Hành động kích hoạt, hủy kích hoạt hoặc kiểm tra trạng thái"
        },
        "pin": {
          "type": "string",
          "pattern": "^[0-9]{4}$",
          "description": "Mã PIN bảo mật gồm 4 chữ số"
        },
        "speed_limit_kph": {
          "type": "integer",
          "minimum": 20,
          "maximum": 80,
          "description": "Giới hạn tốc độ xe tối đa cho phép (km/h)"
        },
        "geofence_radius_meters": {
          "type": "integer",
          "minimum": 100,
          "maximum": 5000,
          "description": "Bán kính vùng an toàn tính từ vị trí đỗ xe ban đầu"
        }
      },
      "required": ["action", "pin"]
    }
  }
}
```

### 1.4. Công cụ mới: Kích hoạt SOS khẩn cấp (`emergency_sos_trigger`)
Gọi trợ giúp khẩn cấp và gửi định vị chính xác khi gặp sự cố nghiêm trọng.

```json
{
  "type": "function",
  "function": {
    "name": "emergency_sos_trigger",
    "description": "Báo động khẩn cấp SOS tới tổng đài cứu hộ và người thân khi gặp tai nạn hoặc sự cố nguy hiểm.",
    "parameters": {
      "type": "object",
      "properties": {
        "severity": {
          "type": "string",
          "enum": ["low", "medium", "critical"],
          "description": "Mức độ khẩn cấp (critical: tai nạn túi khí nổ, low: sự cố thủng lốp cần cứu hộ)"
        },
        "share_medical_info": {
          "type": "boolean",
          "description": "Có cho phép tự động gửi nhóm máu và tiền sử y tế đã cài đặt trước đó hay không"
        }
      },
      "required": ["severity"]
    }
  }
}
```

---

## 2. Quy trình Thực thi Chi tiết (Execution Flow)

Hệ thống xử lý lệnh dựa trên quy trình kiểm soát chặt chẽ từng chặng nhằm tránh gây mất an toàn lái xe:

```mermaid
graph TD
    A[Nhận lệnh JSON từ Agent] --> B{Kiểm tra Registry}
    B -- Không tồn tại --> C[Trả về lỗi: TOOL_NOT_FOUND]
    B -- Tồn tại --> D[Kiểm tra tính hợp lệ của tham số - Validator]
    
    D -- Thiếu tham số/Sai kiểu --> E[Trả về lỗi: INVALID_ARGUMENTS]
    D -- Hợp lệ --> F{Yêu cầu xác nhận lái xe?}
    
    F -- Có ví dụ: SOS, Đặt chỗ sạc sạc có phí --> G[Chờ Xác nhận từ Driver qua HMI/Giọng nói]
    G -- Từ chối --> H[Trả về trạng thái: CANCELLED]
    G -- Đồng ý --> I[Gửi lệnh tới Mock API / CAN Bus]
    
    F -- Không --> I
    
    I --> J{Thực thi thành công?}
    J -- Không --> K{Có hỗ trợ Auto-Retry?}
    K -- Có & Chưa quá giới hạn --> I
    K -- Không/Quá giới hạn --> L[Trả về lỗi: EXECUTION_FAILED]
    
    J -- Thành công --> M[Trả về kết quả có cấu trúc JSON]
```
Trong các tuần tiếp theo, chúng tôi sẽ cụ thể hóa các lớp **Validator**, **Registry**, **Executor** bằng mã nguồn Python thực tế.
