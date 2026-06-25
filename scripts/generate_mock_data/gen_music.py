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

# Danh sách các thể loại âm nhạc/media cần tạo dữ liệu
CATEGORIES = [
    "V-Pop", "Rap Việt", "US-UK", "K-Pop", "Podcast", "Playlist tổng hợp", "Chill / Lofi", "Bolero / Nhạc trữ tình"
]

def generate_music_data():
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
        "../../tests/fixtures/mock_data/multimedia/music.jsonl"
    )
    output_path = os.path.abspath(output_path)
    
    print(f"Đang gọi NVIDIA NIM API để gen dữ liệu cho {len(CATEGORIES)} thể loại...")
    
    results = []
    item_id_counter = 1
    
    for category in tqdm(CATEGORIES, desc="Tạo dữ liệu Music"):
        prompt = f"""
Hãy tạo danh sách gồm ĐÚNG 30 bài hát/podcast/playlist cho thể loại: {category}.
Các bài hát/podcast cần là những nội dung nổi tiếng, phổ biến thực tế.

Trả về kết quả dưới định dạng JSONL (mỗi mục là một dòng chứa 1 chuỗi JSON hợp lệ).
Cấu trúc JSON yêu cầu cho mỗi dòng (không dùng markdown, chỉ in ra json thuần, không in thành mảng):
{{"id": "<tự_gen_id_theo_thể_loại>", "title": "Tên bài hát/podcast/playlist", "artist": "Tên ca sĩ/nghệ sĩ/MC", "genre": "{category}"}}

Ví dụ id: song_101, podcast_05, playlist_12.
KHÔNG in ra bất kỳ text nào khác ngoài 30 dòng JSON.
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
                max_tokens=3000,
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
            print(f"\n❌ Có lỗi xảy ra khi tạo dữ liệu cho {category}: {e}")

    with open(output_path, "w", encoding="utf-8") as f:
        for res in results:
            f.write(res + "\n")

    print(f"✅ Đã tạo thành công dữ liệu và lưu vào: {output_path}")
    print(f"Số dòng đã tạo: {len(results)}")

if __name__ == "__main__":
    generate_music_data()
