import os
import json
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

CONTACT_TYPES = ["police", "fire", "hospital", "family", "roadside_assistance", "insurance", "mechanic"]

def generate_emergency_contacts_data():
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
        "../../tests/fixtures/mock_data/vehicle/emergency_contacts.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print("Đang gọi NVIDIA NIM API để gen dữ liệu Emergency Contacts...")
    
    results = []
    
    prompt = f"""
Hãy tạo danh sách gồm ĐÚNG 20 liên hệ khẩn cấp (Emergency Contacts) bao gồm cả các số hotline chung (cảnh sát, cứu hoả, cứu thương, cứu hộ hãng xe lớn) và số điện thoại cá nhân (vợ, chồng, bố mẹ, thợ sửa xe quen, bảo hiểm).

Trả về kết quả dưới định dạng JSONL (mỗi liên hệ là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{{"id": "<tự_gen_id>", "name": "Tên liên hệ (Cảnh sát/Bệnh viện X/Vợ...)", "phone_number": "Số điện thoại giả lập hoặc thực tế", "type": "<thể_loại>"}}

Trong đó "type" CHỈ ĐƯỢC CHỌN 1 trong các giá trị sau: {', '.join(CONTACT_TYPES)}.

Ví dụ:
{{"id": "contact_01", "name": "Cảnh sát 113", "phone_number": "113", "type": "police"}}
{{"id": "contact_02", "name": "Vợ yêu", "phone_number": "0987654321", "type": "family"}}

Lưu ý:
- KHÔNG in ra bất kỳ text nào khác ngoài 20 dòng JSON.
- Đảm bảo tính đa dạng và thực tế (VD: Tổng đài cứu hộ VinFast, Hotline Bảo hiểm Bảo Việt, số điện thoại người nhà...).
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
            max_tokens=2000,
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
    generate_emergency_contacts_data()
