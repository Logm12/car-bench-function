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

COMPONENTS = [
    "battery", "tire", "brake", "software", "engine", 
    "climate", "infotainment", "sensor", "lighting", "door"
]

def generate_troubleshoot_data():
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
        "../../tests/fixtures/mock_data/vehicle/troubleshoot_kb.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print(f"Đang gọi NVIDIA NIM API để gen dữ liệu cho {len(COMPONENTS)} nhóm linh kiện...")
    
    results = []
    
    for comp in tqdm(COMPONENTS, desc="Tạo dữ liệu Troubleshoot KB"):
        prompt = f"""
Hãy tạo danh sách gồm ĐÚNG 5 lỗi (sự cố) thường gặp liên quan đến nhóm linh kiện xe ô tô: {comp}.

Trả về kết quả dưới định dạng JSONL (mỗi lỗi là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{{"issue": "<từ_khoá_ngắn_gọn_bằng_tiếng_anh_chỉ_lỗi>", "error_code": "<mã_lỗi_tuỳ_ý_ví_dụ_E012>", "component": "{comp}", "description": "Mô tả ngắn gọn lỗi bằng tiếng Việt", "solution": "Hướng dẫn cách xử lý bằng tiếng Việt", "severity": "<mức_độ_nghiêm_trọng>"}}

Trong đó "severity" CHỈ ĐƯỢC CHỌN 1 trong 4 giá trị: "low", "medium", "high", "critical".

Ví dụ:
{{"issue": "battery_overheat", "error_code": "E001", "component": "battery", "description": "Pin quá nhiệt.", "solution": "Tắt máy ngay lập tức và gọi cứu hộ.", "severity": "critical"}}

Lưu ý:
- KHÔNG in ra bất kỳ text nào khác ngoài 5 dòng JSON.
- Phải đảm bảo lời khuyên trong "solution" là an toàn và hợp lý với mức "severity". Lỗi critical thì phải bảo dừng xe/gọi cứu hộ, lỗi low thì có thể khuyên khởi động lại hoặc tự xử lý.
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
                    results.append(line.strip())
                    
        except Exception as e:
            print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu cho nhóm {comp}: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_troubleshoot_data()
