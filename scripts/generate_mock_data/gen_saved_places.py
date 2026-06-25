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

# Thay vì 34 tỉnh, chúng ta chỉ tập trung vào một số bối cảnh hoặc thành phố lớn
CONTEXTS = [
    "Hà Nội", "Hồ Chí Minh", "Đà Nẵng", "Cần Thơ", "Hải Phòng"
]

def generate_saved_places_data():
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
        "../../tests/fixtures/mock_data/navigation/saved_places.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print(f"Đang gọi NVIDIA NIM API để gen dữ liệu cho {len(CONTEXTS)} nhóm bối cảnh...")
    
    results = []
    
    for context in tqdm(CONTEXTS, desc="Tạo dữ liệu Saved Places"):
        prompt = f"""
Hãy tạo danh sách gồm ĐÚNG 10 địa điểm lưu sẵn (Saved Places) mang tính cá nhân hoá của một người dùng sống tại khu vực: {context}.
Các địa điểm này thường là: Nhà riêng, công ty, nhà bố mẹ, trường học của con, nhà bạn thân, quán cafe quen, phòng gym, siêu thị hay đi.

Trả về kết quả dưới định dạng JSONL (mỗi địa điểm là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{{"id": "<tự_gen_id>", "name": "Tên gợi nhớ (VD: Nhà bố mẹ, Trường bé Na, Phòng Gym)", "address": "Địa chỉ cụ thể, Phường, Quận, {context}", "type": "<loại>"}}

Trong đó "type" CHỈ ĐƯỢC CHỌN 1 trong 3 giá trị: "home", "work", hoặc "other".

Ví dụ:
{{"id": "saved_hcm_01", "name": "Nhà", "address": "Chung cư Vinhomes Central Park, Phường 22, Bình Thạnh, Hồ Chí Minh", "type": "home"}}

Lưu ý:
- KHÔNG in ra bất kỳ text nào khác ngoài 10 dòng JSON.
- Đảm bảo địa chỉ là các con phố/quận thực tế ở {context}.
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
            
            # Lưu lại từng dòng hợp lệ
            for line in output_data.split('\n'):
                if line.strip():
                    data = json.loads(line)
                    data.setdefault("label", data.get("name"))
                    results.append(json.dumps(data, ensure_ascii=False))
                    
        except Exception as e:
            print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu cho {context}: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_saved_places_data()
