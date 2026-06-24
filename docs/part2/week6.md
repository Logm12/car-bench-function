# Tuần 6: Bản demo Cuối cùng, Tài liệu Kỹ thuật và Các trường hợp Thử nghiệm

Đây là tuần hoàn thiện dự án, tổng hợp tài liệu hướng dẫn kỹ thuật và xây dựng kịch bản kiểm thử nghiệm thu (UAT Test Cases) để bàn giao module Function Calling.

---

## 1. Kịch bản Kiểm thử Nghiệm thu (Test Case Matrix)

Chúng tôi thiết lập danh sách các trường hợp kiểm thử tự động và thủ công để xác thực độ tin cậy của module:

### 1.1. Các ca kiểm thử thành công (Happy Paths)
| ID | Chức năng kiểm tra | Dữ liệu đầu vào giả định | Kết quả mong đợi |
|---|---|---|---|
| `TC-HP-01` | Lập lộ trình di chuyển | Đích: Tọa độ Hồ Gươm, Tránh: Toll road | Trả về `route_id`, thời gian di chuyển, khoảng cách và danh sách chỉ dẫn. |
| `TC-HP-02` | Đặt chỗ trạm sạc điện | Trạm: `station-01`, Loại đầu sạc: `CCS2`, Thời gian: 60 phút | Đặt chỗ thành công, trả về mã đặt chỗ và số cổng sạc tương ứng. |
| `TC-HP-03` | Điều khiển Smart Home | Thiết bị: `garage_door`, Hành động: `open` | Cửa garage mở thành công, trả về trạng thái mở. |
| `TC-HP-04` | Giám hộ Valet Mode | Hành động: `activate`, PIN: `1234`, Tốc độ tối đa: `50` | Kích hoạt thành công chế độ gửi xe kèm tốc độ giới hạn 50 km/h. |

### 1.2. Các ca kiểm thử lỗi và biên trị (Validation & Error Handling)
| ID | Chức năng kiểm tra | Lỗi giả định | Kết quả mong đợi |
|---|---|---|---|
| `TC-ERR-01` | Sai kiểu dữ liệu tham số | Truyền `duration_min` dạng chữ `"một tiếng"` thay vì số nguyên | Bộ Validator chặn lại, trả về mã lỗi `INVALID_ARGUMENTS` chi tiết. |
| `TC-ERR-02` | Thiếu trường bắt buộc | Gọi `valet_guardian` kích hoạt mà không truyền `pin` | Validator phát hiện thiếu tham số bắt buộc, không cho thực thi. |
| `TC-ERR-03` | Vượt giá trị biên cho phép | Đặt nhiệt độ sưởi ghế sấy lên mức `5` (cho phép tối đa 3) | Hệ thống tự động báo lỗi vượt ngưỡng giá trị cho phép. |

---

## 2. Hướng dẫn Chạy bản Demo Mô phỏng (Interactive Demo Guide)

Hệ thống cung cấp một chương trình CLI tương tác nằm tại [src/main.py](file:///d:/car-agent-function-call/src/main.py) để người dùng chạy thử nghiệm nhanh toàn bộ luồng Function Calling.

### 2.1. Yêu cầu Hệ thống
*   Python từ phiên bản 3.8 trở lên.
*   Không cần cài đặt thư viện ngoài (chỉ sử dụng các thư viện chuẩn của Python như `json`, `datetime`, `re`).

### 2.2. Hướng dẫn chạy CLI Demo
1.  Mở Terminal tại thư mục gốc của dự án.
2.  Chạy lệnh khởi chạy demo:
    ```bash
    python src/main.py
    ```
3.  Hệ thống sẽ chạy một bộ test suite mô phỏng tự động bao gồm:
    *   Mô phỏng gọi hàm lập tuyến đường (`navigation_route_planner`).
    *   Mô phỏng tìm kiếm và đặt trạm sạc điện (`charging_reservation_system`).
    *   Mô phỏng điều khiển điều hòa và thiết bị IoT (`smart_home_gateway`).
    *   Mô phỏng các tình huống lỗi tham số để xem cách Validator bắt lỗi.
4.  Người dùng có thể nhập các đoạn JSON trực tiếp vào giao diện CLI để kiểm tra kết quả trả về của các API xe hơi thời gian thực.
