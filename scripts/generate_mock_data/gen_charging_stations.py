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

CITIES = [
    "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", 
    "Hưng Yên", "Hải Phòng", "Ninh Bình", "Quảng Trị", "Đà Nẵng", 
    "Quảng Ngãi", "Gia Lai", "Khánh Hoà", "Lâm Đồng", "Đắk Lắk", 
    "Hồ Chí Minh", "Đồng Nai", "Tây Ninh", "Cần Thơ", "Vĩnh Long", 
    "Đồng Tháp", "Cà Mau", "An Giang", "Hà Nội", "Huế", "Lai Châu", 
    "Điện Biên", "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hoá", 
    "Nghệ An", "Hà Tĩnh", "Cao Bằng"
]

BRANDS = ["VinFast", "EV One", "V-Charge", "Charge+", "Eboost"]

def generate_charging_stations_data():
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
        "../../tests/fixtures/mock_data/vehicle/charging_stations.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print(f"Đang gọi NVIDIA NIM API để gen dữ liệu cho {len(CITIES)} thành phố...")
    
    results = []
    
    for city in tqdm(CITIES, desc="Tạo dữ liệu Charging Stations"):
        prompt = f"""
Hãy tạo danh sách gồm khoảng 5-10 trạm sạc xe điện (Charging Stations) thực tế hoặc có khả năng tồn tại cao tại thành phố: {city}.
Thương hiệu trạm sạc nên chọn ngẫu nhiên từ: {', '.join(BRANDS)}.

Trả về kết quả dưới định dạng JSONL (mỗi địa điểm là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{{"station_id": "<tự_gen_mã_trạm_theo_city>", "name": "Tên trạm sạc (Vd: Trạm sạc VinFast Vincom...)", "address": "Địa chỉ cụ thể, Phường/Xã, Quận/Huyện, {city}", "total_slots": <tổng_số_cổng_từ_4_đến_20>, "fast_charging": <true_hoặc_false>}}

Ví dụ:
{{"station_id": "station_hcm_01", "name": "Trạm sạc VinFast Landmark 81", "address": "Vinhomes Central Park, Bình Thạnh, Hồ Chí Minh", "total_slots": 10, "fast_charging": true}}

Lưu ý:
- KHÔNG in ra bất kỳ text nào khác ngoài 5 dòng JSON.
- Tổng số cổng sạc (total_slots) nên là số chẵn từ 4 đến 20.
- KHÔNG tạo trường CCS2_available, script sẽ tự xử lý trường này sau để đảm bảo tính hợp lệ.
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
                max_tokens=1500,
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
            
            # Lưu lại từng dòng hợp lệ và bổ sung CCS2_available ngẫu nhiên
            for line in output_data.split('\n'):
                line = line.strip()
                if line:
                    try:
                        data = json.loads(line)
                        total = data.get("total_slots", 10)
                        # CCS2_available luôn nhỏ hơn hoặc bằng total_slots
                        data.setdefault("connector_type", "CCS2")
                        data["CCS2_available"] = random.randint(0, total)
                        data["vacant_slots"] = data["CCS2_available"]
                        results.append(json.dumps(data, ensure_ascii=False))
                    except json.JSONDecodeError:
                        results.append(line)
                        
        except Exception as e:
            print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu cho {city}: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_charging_stations_data()
