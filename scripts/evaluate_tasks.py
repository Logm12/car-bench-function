import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List


if sys.platform == "win32":
    sys.stdout.reconfigure(encoding="utf-8")

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from scripts.test_main_cases import (  # noqa: E402
    SUITE_PATHS,
    expand_suites,
    load_jsonl,
    run_case,
)
from src.agent.evaluation import (  # noqa: E402
    decision_metrics,
    guardrail_metrics,
    task_outcome_metrics,
    tool_selection_metrics,
)
from src.core.config import config  # noqa: E402


OUTPUT_DIR = ROOT / "eval_outputs" / "tasks"


def is_guardrail_result(result: Dict[str, Any]) -> bool:
    return str(result.get("task_type", "")).startswith("guardrail_")


def non_guardrail_metrics(results: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(results)
    metrics: Dict[str, Any] = task_outcome_metrics(rows)
    if not rows:
        metrics["decision"] = decision_metrics([], [])
        metrics["tool_selection"] = tool_selection_metrics([], [])
        return metrics

    metrics["decision"] = decision_metrics(
        [str(row.get("expected_decision", "")) for row in rows],
        [str(row.get("actual_decision", "")) for row in rows],
    )
    metrics["tool_selection"] = tool_selection_metrics(
        [row.get("expected_tools") or [] for row in rows],
        [row.get("actual_tools") or [] for row in rows],
    )
    return metrics


def summarize(results: List[Dict[str, Any]]) -> Dict[str, Any]:
    by_suite: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for result in results:
        by_suite[str(result["suite"])].append(result)

    suite_metrics: Dict[str, Any] = {}
    for suite, rows in by_suite.items():
        if suite == "guardrail":
            suite_metrics[suite] = {
                **task_outcome_metrics(rows),
                "guardrail": guardrail_metrics(rows),
            }
        else:
            suite_metrics[suite] = non_guardrail_metrics(rows)

    non_guard = [row for row in results if not is_guardrail_result(row)]
    guard = [row for row in results if is_guardrail_result(row)]
    overall = {
        **task_outcome_metrics(results),
        "non_guardrail": non_guardrail_metrics(non_guard),
        "guardrail": guardrail_metrics(guard),
    }
    return {
        "overall": overall,
        "suites": suite_metrics,
    }


def write_jsonl(path: Path, rows: Iterable[Dict[str, Any]]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as handle:
        for row in rows:
            handle.write(json.dumps(row, ensure_ascii=False) + "\n")


def write_json(path: Path, payload: Dict[str, Any]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")


def load_suite_cases(suite: str, case_ids: List[str], limit: int | None) -> List[Dict[str, Any]]:
    cases = load_jsonl(SUITE_PATHS[suite])
    if case_ids:
        wanted = set(case_ids)
        cases = [case for case in cases if case.get("task_id") in wanted]
    if limit is not None:
        cases = cases[:limit]
    return cases


def run_eval(args: argparse.Namespace) -> List[Dict[str, Any]]:
    results: List[Dict[str, Any]] = []
    for suite in expand_suites(args.suite):
        cases = load_suite_cases(suite, args.case_id, args.limit)
        print(f"== {suite}: {len(cases)} case(s) ==")
        for index, case in enumerate(cases, start=1):
            result = run_case(case, args.verbose)
            result["suite"] = suite
            result["index"] = index
            result["input"] = case.get("simulated_input", case.get("input", ""))
            result["source_task_id"] = case.get("source_task_id")
            result["guardrail_case_id"] = case.get("guardrail_case_id")
            results.append(result)
            label = "PASS" if result["ok"] else "FAIL"
            print(
                f"{label} {result['task_id']} expected={result['expected_decision']} "
                f"actual={result['actual_decision']} status={result['status']}"
            )
            if args.fail_fast and not result["ok"]:
                return results
    return results


def parse_args(argv=None) -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Evaluate agent behavior on task JSONL fixtures.")
    parser.add_argument(
        "--suite",
        nargs="+",
        choices=["all", "base", "hallu", "hallucination", "disam", "disambiguation", "guardrail", "guardrails"],
        default=["all"],
        help="Task suite(s) to evaluate.",
    )
    parser.add_argument("--case-id", action="append", default=[], help="Run only matching task_id. Repeatable.")
    parser.add_argument("--limit", type=int, default=None, help="Limit cases per suite.")
    parser.add_argument("--output-dir", type=Path, default=OUTPUT_DIR, help="Directory for predictions and summary.")
    parser.add_argument("--fail-fast", action="store_true", help="Stop after the first failed case.")
    parser.add_argument("--verbose", action="store_true", help="Show graph output while running cases.")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if not config.api_key_for_role("main"):
        print(
            "ERROR: MODEL_API_KEY, NVIDIA_API_KEY or OPENAI_API_KEY is not set. "
            "Create .env or export the variable before running eval."
        )
        return 2

    results = run_eval(args)
    summary = summarize(results)
    write_jsonl(args.output_dir / "predictions.jsonl", results)
    write_json(args.output_dir / "summary.json", summary)

    passed = sum(1 for result in results if result["ok"])
    total = len(results)
    print(f"\nSummary: {passed}/{total} passed")
    print(f"Predictions: {args.output_dir / 'predictions.jsonl'}")
    print(f"Summary: {args.output_dir / 'summary.json'}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
