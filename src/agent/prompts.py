from pathlib import Path

_PROMPTS_DIR = Path(__file__).parent.parent / "prompts"

def _load_prompt(filename: str) -> str:
    with open(_PROMPTS_DIR / filename, "r", encoding="utf-8") as f:
        return f.read().strip()

SYSTEM_PROMPT = _load_prompt("system_prompt.txt")
DECISION_PROMPT = _load_prompt("decision_prompt.txt")
SELECTOR_PROMPT = _load_prompt("selector_prompt.txt")
INPUT_GUARD_PROMPT = _load_prompt("input_guard_prompt.txt")
OUTPUT_GUARD_PROMPT = _load_prompt("output_guard_prompt.txt")
