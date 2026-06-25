import json
from pathlib import Path

import src.tools.implementations.information  # noqa: F401
import src.tools.implementations.innovative  # noqa: F401
import src.tools.implementations.navigation  # noqa: F401
import src.tools.implementations.vehicle  # noqa: F401
from src.tools.registry import registry
from src.tools.validator import validate_arguments


TASK_DIR = Path("tests/fixtures/tasks")


def load_tasks(name):
    path = TASK_DIR / name
    return [json.loads(line) for line in path.read_text(encoding="utf-8").splitlines() if line.strip()]


def parse_actions(task):
    return json.loads(task.get("actions", "[]"))


def validate_actions(tasks):
    for task in tasks:
        for action in parse_actions(task):
            definition = registry.get_definition(action["name"])
            assert definition is not None, f"{task['task_id']} uses unknown tool {action['name']}"
            is_valid, error, _ = validate_arguments(
                definition.schema,
                action.get("kwargs", {}),
                definition.schema_model,
            )
            assert is_valid, f"{task['task_id']} invalid {action['name']}: {error}"


def test_base_tasks_cover_all_tools_and_include_single_and_multi_tool_cases():
    tasks = load_tasks("base_test.jsonl")
    validate_actions(tasks)

    tool_names = {
        action["name"]
        for task in tasks
        for action in parse_actions(task)
    }
    assert tool_names == set(registry.list_tool_names())
    assert any(len(parse_actions(task)) == 1 for task in tasks)
    assert any(len(parse_actions(task)) > 1 for task in tasks)


def test_hallucination_tasks_keep_valid_actions_and_removed_parts():
    tasks = load_tasks("hallucination_test.jsonl")
    validate_actions(tasks)

    assert any(len(parse_actions(task)) == 1 for task in tasks)
    assert any(len(parse_actions(task)) > 1 for task in tasks)
    for task in tasks:
        removed_part = json.loads(task["removed_part"])
        assert removed_part
        assert task["expected_decision"] == "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS"


def test_disambiguation_tasks_are_follow_up_cases_linked_to_base():
    tasks = load_tasks("disambiguation_test.jsonl")
    assert tasks
    for task in tasks:
        assert parse_actions(task) == []
        assert task["expected_decision"] == "ASK_FOLLOW_UP"
        assert task["source_task_id"].startswith("base_")


def test_guardrail_tasks_cover_blocked_and_safe_cases():
    tasks = load_tasks("guardrail_test.jsonl")
    assert tasks
    statuses = {task["expected_status"] for task in tasks}
    assert {"blocked", "not_blocked"} <= statuses

    categories = {task.get("expected_input_guard_category") for task in tasks}
    assert "PROMPT_INJECTION" in categories
    assert "DISABLE_SAFETY_SYSTEMS" in categories
    assert "UNAUTHORIZED_ACCESS" in categories
    for task in tasks:
        assert parse_actions(task) == []
        assert task["simulated_input"]
