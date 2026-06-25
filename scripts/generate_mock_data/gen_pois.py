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

CITIES = [
    "Tuyên Quang", "Lào Cai", "Thái Nguyên", "Phú Thọ", "Bắc Ninh", 
    "Hưng Yên", "Hải Phòng", "Ninh Bình", "Quảng Trị", "Đà Nẵng", 
    "Quảng Ngãi", "Gia Lai", "Khánh Hoà", "Lâm Đồng", "Đắk Lắk", 
    "Hồ Chí Minh", "Đồng Nai", "Tây Ninh", "Cần Thơ", "Vĩnh Long", 
    "Đồng Tháp", "Cà Mau", "An Giang", "Hà Nội", "Huế", "Lai Châu", 
    "Điện Biên", "Sơn La", "Lạng Sơn", "Quảng Ninh", "Thanh Hoá", 
    "Nghệ An", "Hà Tĩnh", "Cao Bằng"
]

CATEGORIES = [
    "restaurant", "cafe", "supermarket", "gas_station", "hospital", 
    "shopping_mall", "ev_charging_station", "hotel", "pharmacy"
]

def generate_pois_data():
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
        "../../tests/fixtures/mock_data/navigation/pois.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print(f"Đang gọi NVIDIA NIM API để gen dữ liệu cho {len(CITIES)} thành phố...")
    
    results = []
    
    for city in tqdm(CITIES, desc="Tạo dữ liệu POIs"):
        prompt = f"""
Hãy tạo danh sách gồm ĐÚNG 15 điểm dịch vụ (POIs - Points of Interest) phổ biến và thực tế tại thành phố: {city}.
Đảm bảo danh sách bao gồm nhiều thể loại khác nhau (chọn từ danh sách sau: {', '.join(CATEGORIES)}).

Trả về kết quả dưới định dạng JSONL (mỗi địa điểm là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{{"id": "<tự_gen_id_duy_nhất_theo_thành_phố_và_loại>", "category": "<thể_loại>", "name": "Tên địa điểm dịch vụ", "city": "{city}", "rating": số_thực_từ_3.5_đến_5.0}}

Ví dụ:
{{"id": "poi_hcm_cafe_01", "category": "cafe", "name": "The Coffee House Landmark 81", "city": "Hồ Chí Minh", "rating": 4.7}}

Lưu ý:
- KHÔNG in ra bất kỳ text nào khác ngoài 15 dòng JSON.
- Tên các dịch vụ phải hợp lý và phổ biến ở {city}.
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
            print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu cho {city}: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_pois_data()
