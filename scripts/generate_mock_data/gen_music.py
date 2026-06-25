import json
import os
from openai import OpenAI
from dotenv import load_dotenv

load_dotenv()

try:
    from tqdm import tqdm
except ImportError:
    print("Please install tqdm: pip install tqdm")
    raise SystemExit(1)


CATEGORIES = [
    {"genre": "V-Pop", "media_type": "music", "prefix": "media_music_vpop"},
    {"genre": "Rap Việt", "media_type": "music", "prefix": "media_music_rap"},
    {"genre": "US-UK", "media_type": "music", "prefix": "media_music_usuk"},
    {"genre": "K-Pop", "media_type": "music", "prefix": "media_music_kpop"},
    {"genre": "Chill / Lofi", "media_type": "music", "prefix": "media_music_lofi"},
    {"genre": "Traffic Radio", "media_type": "radio", "prefix": "media_radio"},
    {"genre": "Podcast", "media_type": "podcast", "prefix": "media_podcast"},
    {"genre": "Audiobook", "media_type": "audiobook", "prefix": "media_audiobook"},
]

ALLOWED_MEDIA_TYPES = {"music", "radio", "podcast", "audiobook"}


def strip_markdown_block(output_data: str) -> str:
    if not output_data.startswith("```"):
        return output_data.strip()
    lines = output_data.splitlines()
    if lines and lines[0].startswith("```"):
        lines = lines[1:]
    if lines and lines[-1].startswith("```"):
        lines = lines[:-1]
    return "\n".join(lines).strip()


def normalize_record(record: dict, category: dict, index: int) -> dict:
    media_type = record.get("media_type") or category["media_type"]
    if media_type not in ALLOWED_MEDIA_TYPES:
        media_type = category["media_type"]
    return {
        "id": f"{category['prefix']}_{index:03d}",
        "title": str(record.get("title") or f"{category['genre']} item {index}"),
        "artist": str(record.get("artist") or record.get("creator") or "Unknown"),
        "genre": str(record.get("genre") or category["genre"]),
        "media_type": media_type,
    }


def generate_music_data():
    api_key = os.environ.get("NVIDIA_API_KEY")
    if not api_key:
        print("Please set NVIDIA_API_KEY, for example: set NVIDIA_API_KEY=nvapi-...")
        return

    client = OpenAI(
        base_url="https://integrate.api.nvidia.com/v1",
        api_key=api_key,
    )

    output_path = os.path.join(
        os.path.dirname(__file__),
        "../../tests/fixtures/mock_data/multimedia/music.jsonl",
    )
    output_path = os.path.abspath(output_path)

    results = []
    for category in tqdm(CATEGORIES, desc="Generate media catalog"):
        prompt = f"""
Create exactly 12 realistic in-car media catalog records for this category:
- genre: {category["genre"]}
- media_type: {category["media_type"]}

Return JSONL only. Each line must be one JSON object:
{{"title": "media title", "artist": "artist, station, host, or author", "genre": "{category["genre"]}", "media_type": "{category["media_type"]}"}}

Important:
- media_type must be one of: music, radio, podcast, audiobook.
- Do not use playlist as media_type. If you create a playlist-like title, keep media_type as music.
- Do not output markdown, comments, or a JSON array.
"""
        try:
            completion = client.chat.completions.create(
                model="meta/llama-3.1-70b-instruct",
                messages=[
                    {
                        "role": "system",
                        "content": "You are a JSONL data generator. Output only valid JSONL with no extra text.",
                    },
                    {"role": "user", "content": prompt},
                ],
                temperature=0.7,
                top_p=1,
                max_tokens=2400,
            )

            output_data = strip_markdown_block(completion.choices[0].message.content.strip())
            for index, line in enumerate(output_data.splitlines(), start=1):
                if not line.strip():
                    continue
                record = json.loads(line)
                results.append(normalize_record(record, category, index))
        except Exception as exc:
            print(f"\nFailed to generate media records for {category['genre']}: {exc}")

    with open(output_path, "w", encoding="utf-8") as file:
        for record in results:
            file.write(json.dumps(record, ensure_ascii=False) + "\n")

    print(f"Generated {len(results)} media records at: {output_path}")


if __name__ == "__main__":
    generate_music_data()
