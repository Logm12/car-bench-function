import sys
import time

if sys.platform.startswith("win"):
    try:
        sys.stdout.reconfigure(encoding='utf-8')
        sys.stderr.reconfigure(encoding='utf-8')
    except AttributeError:
        pass

from src.agent_connector import AgentConnector

def run_auto_demo(connector: AgentConnector):
    print("=" * 60)
    print("      MÔ PHỎNG HỆ THỐNG CAR FUNCTION CALLING DEMO")
    print("=" * 60)
    
    # 1. Happy Path - Navigation Route Planning
    print("\n--- [CASE 1: HAPPY PATH - DẪN ĐƯỜNG] ---")
    query = "Dẫn đường cho anh đi Hồ Gươm tránh trạm thu phí"
    response = connector.handle_user_request(query)
    print(f"[Agent Response]: {response}")
    time.sleep(1)

    # 2. Happy Path - EV Charging Station Booking
    print("\n--- [CASE 2: HAPPY PATH - ĐẶT CHỖ TRẠM SẠC EV] ---")
    query = "Đặt chỗ sạc tại Landmark 81 cổng CCS2 trong 90 phút"
    response = connector.handle_user_request(query)
    print(f"[Agent Response]: {response}")
    time.sleep(1)

    # 3. Happy Path - Smart Home Gateway Control
    print("\n--- [CASE 3: HAPPY PATH - SMART HOME] ---")
    query = "Mở cửa cuốn garage ở nhà"
    response = connector.handle_user_request(query)
    print(f"[Agent Response]: {response}")
    time.sleep(1)

    # 4. Validation Error Path - Seat Heat out of range (Level 5)
    print("\n--- [CASE 4: LỖI THAM SỐ (VALIDATION ERROR)] ---")
    query = "Đặt sấy ghế lái lên mức 5"
    response = connector.handle_user_request(query)
    print(f"[Agent Response]: {response}")
    time.sleep(1)

    # 5. Recoverable Error & Auto-Retry Loop Path
    print("\n--- [CASE 5: THỬ LẠI TỰ ĐỘNG (AUTO-RETRY LOOP)] ---")
    query = "Dẫn đường qua điểm kiểm tra thử lại"
    response = connector.handle_user_request(query)
    print(f"[Agent Response]: {response}")
    time.sleep(1)

    # 6. Emergency SOS Trigger
    print("\n--- [CASE 6: KHẨN CẤP SOS] ---")
    query = "Khẩn cấp có tai nạn đâm xe nặng rồi!"
    response = connector.handle_user_request(query)
    print(f"[Agent Response]: {response}")
    print("=" * 60)
    print("              HẾT KỊCH BẢN MÔ PHỎNG TỰ ĐỘNG")
    print("=" * 60)

def main():
    connector = AgentConnector()
    
    # Check if run with non-interactive flag or auto demo only
    if len(sys.argv) > 1 and sys.argv[1] == "--auto":
        run_auto_demo(connector)
        return

    # Run auto demo first to demonstrate features
    run_auto_demo(connector)
    
    # Enter interactive loop
    print("\nNhập các câu lệnh tiếng Việt dưới đây để thử nghiệm tương tác.")
    print("Nhập 'exit' hoặc 'quit' để thoát.\n")
    print("Gợi ý các câu lệnh:")
    print(" - 'Dẫn đường đến Vinhomes Ocean Park'")
    print(" - 'Đặt sấy ghế lái mức 2'")
    print(" - 'Bật điều hòa nhà mình lên 24 độ'")
    print(" - 'Kích hoạt chế độ gửi xe mã pin 9999 tốc độ 40'")
    
    while True:
        try:
            user_input = input("\nBạn muốn ra lệnh gì cho xe? > ").strip()
            if not user_input:
                continue
            if user_input.lower() in ["exit", "quit", "thoát"]:
                print("Tạm biệt anh/chị!")
                break
                
            response = connector.handle_user_request(user_input)
            print(f"\n[Trợ Lý Phản Hồi]: {response}")
        except KeyboardInterrupt:
            print("\nĐã thoát chương trình.")
            break
        except Exception as e:
            print(f"Có lỗi xảy ra: {e}")

if __name__ == "__main__":
    main()
