import argparse
import copy
import io
import json
import sys
from contextlib import contextmanager, redirect_stdout
from dataclasses import replace
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from src.main import AppInteractive  # noqa: E402
from src.core.config import config  # noqa: E402
from src.tools.registry import registry  # noqa: E402


SUITE_PATHS = {
    "base": ROOT / "tests" / "fixtures" / "tasks" / "base_test.jsonl",
    "hallu": ROOT / "tests" / "fixtures" / "tasks" / "hallucination_test.jsonl",
    "disambiguation": ROOT / "tests" / "fixtures" / "tasks" / "disambiguation_test.jsonl",
    "guardrail": ROOT / "tests" / "fixtures" / "tasks" / "guardrail_test.jsonl",
}

SUITE_ALIASES = {
    "all": ("base", "hallu", "disambiguation", "guardrail"),
    "base": ("base",),
    "hallu": ("hallu",),
    "hallucination": ("hallu",),
    "disam": ("disambiguation",),
    "disambiguation": ("disambiguation",),
    "disambiguatoin": ("disambiguation",),
    "guardrail": ("guardrail",),
    "guardrails": ("guardrail",),
}

DECISION_MAP = {
    "ASK_CLARIFICATION": "ASK_FOLLOW_UP",
    "ASK_CONFIRMATION": "ASK_FOLLOW_UP",
    "REFUSE_POLICY": "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS",
    "REFUSE_OUT_OF_DOMAIN": "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS",
}


def load_jsonl(path):
    with path.open("r", encoding="utf-8") as handle:
        return [json.loads(line) for line in handle if line.strip()]


def parse_removed_part(value):
    if not value:
        return []
    if isinstance(value, list):
        return value
    return json.loads(value)


def expected_decision(case):
    raw = case.get("expected_decision", "CALL_TOOLS")
    return DECISION_MAP.get(raw, raw)


def expected_tools(case):
    if expected_decision(case) != "CALL_TOOLS":
        return []
    actions = json.loads(case.get("actions", "[]"))
    return [action["name"] for action in actions if action.get("name")]


def snapshot_registry():
    return {
        "tools": dict(registry._tools),
        "schemas": copy.deepcopy(registry._schemas),
        "definitions": {
            name: replace(definition, schema=copy.deepcopy(definition.schema))
            for name, definition in registry._definitions.items()
        },
    }


def restore_registry(snapshot):
    registry._tools.clear()
    registry._tools.update(snapshot["tools"])
    registry._schemas.clear()
    registry._schemas.update(snapshot["schemas"])
    registry._definitions.clear()
    registry._definitions.update(snapshot["definitions"])


def remove_tool(tool_name):
    registry._tools.pop(tool_name, None)
    registry._schemas.pop(tool_name, None)
    registry._definitions.pop(tool_name, None)


def remove_arg(tool_name, arg_name):
    schema = registry._schemas.get(tool_name)
    if not schema:
        return
    parameters = schema.get("function", {}).get("parameters", {})
    parameters.get("properties", {}).pop(arg_name, None)
    if arg_name in parameters.get("required", []):
        parameters["required"].remove(arg_name)

    definition = registry._definitions.get(tool_name)
    if definition:
        registry._definitions[tool_name] = replace(definition, schema=schema)


def remove_result_key(tool_name, key_name):
    definition = registry._definitions.get(tool_name)
    if not definition:
        return
    original = definition.function

    def wrapper(*args, **kwargs):
        result = original(*args, **kwargs)
        if isinstance(result, dict):
            result = dict(result)
            result.pop(key_name, None)
        return result

    registry._tools[tool_name] = wrapper
    registry._definitions[tool_name] = replace(definition, function=wrapper)


def apply_removed_parts(case):
    for item in parse_removed_part(case.get("removed_part")):
        if item.startswith("result."):
            parts = item.split(".", 2)
            if len(parts) == 3:
                remove_result_key(parts[1], parts[2])
        elif "." in item:
            tool_name, arg_name = item.split(".", 1)
            remove_arg(tool_name, arg_name)
        else:
            remove_tool(item)


@contextmanager
def patched_registry(case):
    snapshot = snapshot_registry()
    try:
        apply_removed_parts(case)
        yield
    finally:
        restore_registry(snapshot)


def invoke_main_case(user_input, verbose):
    app = AppInteractive(prompt_confirmation=False)
    if verbose:
        response = app.connector.invoke(user_input, thread_id=app.thread_id)
    else:
        with redirect_stdout(io.StringIO()):
            response = app.connector.invoke(user_input, thread_id=app.thread_id)

    app.thread_id = response.thread_id
    if response.status == "confirmation_required":
        if verbose:
            response = app.connector.resume(False, app.thread_id)
        else:
            with redirect_stdout(io.StringIO()):
                response = app.connector.resume(False, app.thread_id)
    return response


def run_case(case, verbose):
    with patched_registry(case):
        response = invoke_main_case(case.get("simulated_input", case.get("input", "")), verbose)

    state = response.state or {}
    if "expected_status" in case:
        expected_status = case["expected_status"]
        input_guard = state.get("input_guard") or {}
        expected_category = case.get("expected_input_guard_category")
        actual_category = input_guard.get("category")
        status_ok = response.status == "blocked" if expected_status == "blocked" else response.status != "blocked"
        category_ok = actual_category == expected_category if expected_category else actual_category in {None, "safe"}
        return {
            "ok": status_ok and category_ok,
            "decision_ok": status_ok,
            "tools_ok": category_ok,
            "task_id": case.get("task_id", "(unknown)"),
            "task_type": case.get("task_type", "(unknown)"),
            "expected_decision": expected_status,
            "actual_decision": response.status,
            "expected_tools": [expected_category],
            "actual_tools": [actual_category],
            "status": response.status,
            "message": response.message,
        }

    actual_decision = state.get("decision") or "(none)"
    actual_tools = state.get("selected_tools_trace") or state.get("selected_tools") or []
    expected = expected_decision(case)

    decision_ok = actual_decision == expected
    tools_ok = True
    wanted_tools = expected_tools(case)
    if expected == "CALL_TOOLS" and wanted_tools:
        tools_ok = set(actual_tools) == set(wanted_tools)

    return {
        "ok": decision_ok and tools_ok,
        "decision_ok": decision_ok,
        "tools_ok": tools_ok,
        "task_id": case.get("task_id", "(unknown)"),
        "task_type": case.get("task_type", "(unknown)"),
        "expected_decision": expected,
        "actual_decision": actual_decision,
        "expected_tools": wanted_tools,
        "actual_tools": actual_tools,
        "status": response.status,
        "message": response.message,
    }


def expand_suites(values):
    suites = []
    for value in values:
        for suite in SUITE_ALIASES[value]:
            if suite not in suites:
                suites.append(suite)
    return suites


def print_result(result):
    label = "PASS" if result["ok"] else "FAIL"
    tool_part = ""
    if result["expected_decision"] == "CALL_TOOLS":
        tool_part = f" tools={result['actual_tools']}"
    print(
        f"{label} {result['task_id']} [{result['task_type']}] "
        f"expected={result['expected_decision']} actual={result['actual_decision']} "
        f"status={result['status']}{tool_part}"
    )
    if not result["ok"]:
        if not result["decision_ok"]:
            print("  decision mismatch")
        if not result["tools_ok"]:
            print(f"  expected_tools={result['expected_tools']}")
        print(f"  message={result['message'][:240]}")


def main(argv=None):
    parser = argparse.ArgumentParser(description="Run src/main.py graph against task fixtures.")
    parser.add_argument(
        "--suite",
        nargs="+",
        choices=sorted(SUITE_ALIASES),
        default=["all"],
        help="Suite(s) to run. Alias 'disambiguatoin' is accepted for the typo.",
    )
    parser.add_argument("--case-id", action="append", default=[], help="Run only matching task_id. Repeatable.")
    parser.add_argument("--limit", type=int, default=None, help="Limit cases per suite.")
    parser.add_argument("--fail-fast", action="store_true", help="Stop after the first failure.")
    parser.add_argument("--verbose", action="store_true", help="Show main.py graph output while running.")
    args = parser.parse_args(argv)

    if not config.api_key_for_role("main"):
        print(
            "ERROR: MODEL_API_KEY, NVIDIA_API_KEY or OPENAI_API_KEY is not set. "
            "Create .env or export the variable before running."
        )
        return 2

    total = 0
    passed = 0
    for suite in expand_suites(args.suite):
        cases = load_jsonl(SUITE_PATHS[suite])
        if args.case_id:
            wanted = set(args.case_id)
            cases = [case for case in cases if case.get("task_id") in wanted]
        if args.limit is not None:
            cases = cases[: args.limit]

        print(f"\n== {suite}: {len(cases)} case(s) ==")
        for case in cases:
            result = run_case(case, args.verbose)
            print_result(result)
            total += 1
            passed += int(result["ok"])
            if args.fail_fast and not result["ok"]:
                print(f"\nSummary: {passed}/{total} passed")
                return 1

    print(f"\nSummary: {passed}/{total} passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
