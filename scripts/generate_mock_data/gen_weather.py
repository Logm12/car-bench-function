import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

try:
    from tqdm import tqdm
except ImportError:
    print("Vui lòng cài đặt tqdm: pip install tqdm")
    exit(1)

# Danh sách 34 tỉnh/thành phố theo quy hoạch sáp nhập
CITIES = [
    "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", 
    "Hưng Yên", "Hải Phòng", "Ninh Bình", "Quảng Trị", "Đà Nẵng", 
    "Quảng Ngãi", "Gia Lai", "Khánh Hoà", "Lâm Đồng", "Đắk Lắk", 
    "Hồ Chí Minh", "Đồng Nai", "Tây Ninh", "Cần Thơ", "Vĩnh Long", 
    "Đồng Tháp", "Cà Mau", "An Giang", "Hà Nội", "Huế", "Lai Châu", 
    "Điện Biên", "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hoá", 
    "Nghệ An", "Hà Tĩnh", "Cao Bằng"
]

def generate_weather_data():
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
        "../../tests/fixtures/mock_data/information/weather.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print(f"Đang gọi NVIDIA NIM API để gen dữ liệu cho {len(CITIES)} tỉnh thành...")
    
    results = []
    for city in tqdm(CITIES, desc="Tạo dữ liệu thời tiết"):
        prompt = f"""
Hãy tạo dữ liệu thời tiết giả lập cho tỉnh/thành phố: {city} tại Việt Nam.

Chỉ trả về MỘT chuỗi JSON hợp lệ duy nhất với cấu trúc sau (không dùng markdown, chỉ in ra json thuần):
{{"city": "{city}", "temperature": Số nguyên (nhiệt độ C), "condition": "Trạng thái thời tiết (vd: Nắng nhẹ, Mưa rào)", "humidity": Số nguyên (độ ẩm %), "forecast": "Dự báo ngắn (vd: Trời trong, không mưa)"}}

Lưu ý: Thời tiết cần hợp lý với vùng miền của {city}.
"""
        try:
            completion = client.chat.completions.create(
                model="meta/llama-3.1-70b-instruct",
                messages=[
                    {"role": "system", "content": "You are a helpful JSON data generator. You output only valid JSON without any extra markdown or text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.7,
                top_p=1,
                max_tokens=150,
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

            data = json.loads(output_data)
            temperature = data.pop("temperature", data.get("temperature_c", 30))
            humidity = data.pop("humidity", data.get("humidity_pct", 60))
            data["temperature_c"] = temperature
            data["humidity_pct"] = humidity
            data.setdefault("uv_index", 7 if temperature >= 30 else 5 if temperature >= 25 else 3)
            data.setdefault("aqi", 90 if humidity >= 80 else 65)
            results.append(json.dumps(data, ensure_ascii=False))
        except Exception as e:
            print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu cho {city}: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_weather_data()
