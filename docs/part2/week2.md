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

### 1.5. Nhóm Điều khiển Xe (`vehicle_control`)
Gom nhóm các chức năng điều khiển thiết bị trên xe (điều hòa, ghế, cửa sổ, đèn, v.v.).

```json
{
  "type": "function",
  "function": {
    "name": "vehicle_control",
    "description": "Điều khiển các chức năng cơ bản của xe như điều hòa (AC, nhiệt độ), sưởi/làm mát ghế, đóng mở cửa sổ/cửa sổ trời, và bật/tắt đèn.",
    "parameters": {
      "type": "object",
      "properties": {
        "domain": {
          "type": "string",
          "enum": ["climate", "seat", "body", "light", "drive_mode"],
          "description": "Nhóm chức năng cần điều khiển"
        },
        "device": {
          "type": "string",
          "description": "Thiết bị cụ thể (ví dụ: ac, temp, fan, window, headlight)"
        },
        "action": {
          "type": "string",
          "enum": ["set", "increase", "decrease", "on", "off"],
          "description": "Hành động thực hiện"
        },
        "value": {
          "type": "string",
          "description": "Giá trị cần đặt (ví dụ: '24' độ, mức quạt '3', 'true'/'false')"
        },
        "position": {
          "type": "string",
          "enum": ["driver", "passenger", "front", "rear", "all"],
          "description": "Vị trí trong xe"
        }
      },
      "required": ["domain", "device", "action"]
    }
  }
}
```

### 1.6. Nhóm Đa phương tiện (`multimedia_control`)
Điều khiển nhạc, radio, podcast.

```json
{
  "type": "function",
  "function": {
    "name": "multimedia_control",
    "description": "Điều khiển phát nhạc, radio, podcast, audiobook.",
    "parameters": {
      "type": "object",
      "properties": {
        "command": {
          "type": "string",
          "enum": ["play", "pause", "next", "prev", "search", "stop"]
        },
        "media_type": {
          "type": "string",
          "enum": ["music", "radio", "podcast", "audiobook"]
        },
        "target": {
          "type": "string",
          "description": "Tên bài hát, ca sĩ, hoặc kênh radio cần phát"
        }
      },
      "required": ["command"]
    }
  }
}
```

### 1.7. Nhóm Liên lạc (`communication_control`)
Quản lý cuộc gọi và danh bạ.

```json
{
  "type": "function",
  "function": {
    "name": "communication_control",
    "description": "Thực hiện cuộc gọi thoại, tra cứu danh bạ, hiển thị lịch sử cuộc gọi.",
    "parameters": {
      "type": "object",
      "properties": {
        "intent": {
          "type": "string",
          "enum": ["call", "search_contact", "history", "accept", "reject"]
        },
        "target": {
          "type": "string",
          "description": "Tên người trong danh bạ hoặc số điện thoại"
        }
      },
      "required": ["intent"]
    }
  }
}
```

### 1.8. Nhóm Bản đồ & Dẫn đường (`navigation_route_planner` & `navigation_poi_searcher`)

```json
{
  "type": "function",
  "function": {
    "name": "navigation_route_planner",
    "description": "Lập lộ trình từ vị trí hiện tại đến điểm đến, hỗ trợ các tùy chọn tuyến đường.",
    "parameters": {
      "type": "object",
      "properties": {
        "destination": {
          "type": "string",
          "description": "Địa chỉ hoặc tên điểm đến"
        },
        "route_preference": {
          "type": "string",
          "enum": ["fastest", "shortest", "avoid_tolls", "avoid_highways"],
          "description": "Tiêu chí tìm đường"
        }
      },
      "required": ["destination"]
    }
  }
}
```

```json
{
  "type": "function",
  "function": {
    "name": "navigation_poi_searcher",
    "description": "Tìm kiếm các điểm quan tâm (trạm xăng, trạm sạc, nhà hàng, trạm dừng chân) dọc đường.",
    "parameters": {
      "type": "object",
      "properties": {
        "category": {
          "type": "string",
          "enum": ["gas_station", "ev_charging", "restaurant", "hospital", "parking"],
          "description": "Loại địa điểm"
        },
        "search_radius_km": {
          "type": "integer",
          "description": "Bán kính tìm kiếm tính bằng km"
        }
      },
      "required": ["category"]
    }
  }
}
```

### 1.9. Nhóm Thông tin & Tiện ích Tham khảo (`weather_assistant` & `vehicle_troubleshooter_kb`)

```json
{
  "type": "function",
  "function": {
    "name": "weather_assistant",
    "description": "Tra cứu thông tin thời tiết hiện tại hoặc dự báo tương lai.",
    "parameters": {
      "type": "object",
      "properties": {
        "location": {
          "type": "string",
          "description": "Tên thành phố hoặc vị trí (bỏ trống nếu muốn xem tại vị trí xe)"
        },
        "date": {
          "type": "string",
          "description": "Ngày muốn xem (today, tomorrow, hoặc định dạng YYYY-MM-DD)"
        }
      }
    }
  }
}
```

```json
{
  "type": "function",
  "function": {
    "name": "vehicle_troubleshooter_kb",
    "description": "Tra cứu sổ tay HDSD xe, chẩn đoán lỗi trên taplo và thông tin phần mềm.",
    "parameters": {
      "type": "object",
      "properties": {
        "query": {
          "type": "string",
          "description": "Mô tả vấn đề hoặc tên đèn cảnh báo"
        },
        "category": {
          "type": "string",
          "enum": ["user_manual", "error_code", "software_update"],
          "description": "Phân loại thông tin cần tra cứu"
        }
      },
      "required": ["query"]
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

---

## 📚 Nghiên cứu Tham khảo (Research Papers)
Khi thiết kế Schema cho các cụm công cụ, các nguyên tắc khai báo được đúc kết từ:
*   **When2Call: Learning to Call Tools at the Right Time** ([arXiv:2504.18851](https://arxiv.org/pdf/2504.18851))
    *   *Hỗ trợ cho:* Mục 1 (Thiết kế Sơ đồ Công cụ). Hướng dẫn thiết kế mô tả (`description`) và định cấu hình tham số trực quan, giúp LLM xác định chính xác thời điểm nào cần kích hoạt Tool (When to call) và khi nào không cần, giảm thiểu rủi ro gọi hàm sai mục đích.
