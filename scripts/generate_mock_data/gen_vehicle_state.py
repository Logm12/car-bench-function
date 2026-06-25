import os
import json
import random
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

try:
    from tqdm import tqdm
except ImportError:
    print("Vui lòng cài đặt tqdm: pip install tqdm")
    exit(1)

def generate_vehicle_state_data():
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        print("Vui lòng thiết lập biến môi trường NVIDIA_API_KEY")
        print("Ví dụ: set NVIDIA_API_KEY=nvapi-...")
        return

    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key
    )

    output_path = os.path.join(
        os.path.dirname(__file__), 
        "../../tests/fixtures/mock_data/vehicle/vehicle_state.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print("Đang gọi NVIDIA NIM API để gen dữ liệu Vehicle State...")
    
    results = []
    
    prompt = """
Hãy tạo danh sách gồm ĐÚNG 20 bản ghi mô phỏng trạng thái của một chiếc xe ô tô điện (Vehicle State) ở các tình huống sử dụng khác nhau.
Ví dụ: Lúc đang chạy trên đường cao tốc (pin đầy, cửa đóng kín, điều hoà bật), lúc đang sạc (pin đang nạp, cửa mở, tắt điều hoà), lúc xe cạn pin, v.v...

Trả về kết quả dưới định dạng JSONL (mỗi trạng thái xe là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{"state_id": "<tự_gen_mã_vs_tuỳ_ý_ví_dụ_vs_001>", "battery_soc": <số_từ_0_đến_100>, "range_km": <tự_tính_toán_dựa_trên_battery_soc>, "climate": {"ac_on": <true/false>, "fan_speed": <số_từ_0_đến_7>, "temp_driver": <số_từ_18_đến_30>, "temp_passenger": <số_từ_18_đến_30>}, "windows": {"driver": <số_từ_0_đến_100_chi_chiều_mở>, "passenger": <0-100>, "sunshade": <0-100>}, "doors": {"locked": <true/false>}}

Lưu ý QUAN TRỌNG:
- Mức pin 100% tương đương khoảng 400km (range_km). Tức là range_km phải tỉ lệ thuận với battery_soc (ví dụ SOC=50 thì range_km khoảng 200).
- "windows" có giá trị từ 0 (đóng kín hoàn toàn) đến 100 (mở hoàn toàn).
- KHÔNG in ra bất kỳ text nào khác ngoài 20 dòng JSON.
"""
    try:
        completion = client.chat.completions.create(
            model="meta/llama-3.1-70b-instruct",
            messages=[
                {"role": "system", "content": "You are a helpful JSON data generator. You output only valid JSONL format without any extra markdown or text."},
                {"role": "user", "content": prompt}
            ],
            temperature=0.7,
            top_p=1,
            max_tokens=2500,
        )

        output_data = completion.choices[0].message.content.strip()
        
        # Xử lý bỏ markdown block nếu LLM lỡ in ra
        if output_data.startswith("```"):
            lines = output_data.split('\n')
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines[-1].startswith("```"):
                lines = lines[:-1]
            output_data = '\n'.join(lines).strip()
        
        # Lưu lại từng dòng hợp lệ
        for line in output_data.split('\n'):
            if line.strip():
                results.append(line.strip())
                
    except Exception as e:
        print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_vehicle_state_data()
