import argparse
import json
import sys
from collections import defaultdict
from pathlib import Path
from typing import Any, Dict, Iterable, List

from tqdm import tqdm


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
    pass_k_metrics,
    task_outcome_metrics,
    tool_selection_metrics,
)
from src.core.config import config  # noqa: E402


OUTPUT_DIR = ROOT / "eval_outputs" / "tasks"
NO_DECISION_OUTPUT_DIR = ROOT / "eval_outputs" / "tasks_no_decision"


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


def no_decision_task_outcome_metrics(results: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(results)
    total = len(rows)
    if total == 0:
        return {
            "total": 0,
            "pass_rate": 0.0,
            "behavior_pass_rate": 0.0,
            "tool_pass_rate": 0.0,
        }
    return {
        "total": total,
        "pass_rate": sum(bool(row.get("ok")) for row in rows) / total,
        "behavior_pass_rate": sum(bool(row.get("behavior_ok")) for row in rows) / total,
        "tool_pass_rate": sum(bool(row.get("tools_ok")) for row in rows) / total,
    }


def non_guardrail_metrics_without_decision(results: Iterable[Dict[str, Any]]) -> Dict[str, Any]:
    rows = list(results)
    metrics: Dict[str, Any] = no_decision_task_outcome_metrics(rows)
    metrics["tool_selection"] = tool_selection_metrics(
        [row.get("expected_tools") or [] for row in rows],
        [row.get("actual_tools") or [] for row in rows],
    )
    return metrics


def behavior_ok_without_decision(result: Dict[str, Any]) -> bool:
    if is_guardrail_result(result):
        return bool(result.get("ok"))

    expected = str(result.get("expected_decision", ""))
    status = str(result.get("status", ""))
    actual_tools = result.get("actual_tools") or []

    if expected == "CALL_TOOLS":
        return bool(result.get("tools_ok")) and status not in {
            "blocked",
            "clarification_required",
            "unsupported",
        }
    if expected == "ASK_FOLLOW_UP":
        return status == "clarification_required" and not actual_tools
    if expected == "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS":
        return status == "unsupported" and not actual_tools
    if expected == "ANSWER_DIRECTLY":
        return status == "completed" and not actual_tools
    return bool(result.get("ok"))


def apply_no_decision_scoring(result: Dict[str, Any]) -> Dict[str, Any]:
    scored = dict(result)
    scored["decision_ignored"] = True
    scored["raw_ok"] = bool(result.get("ok"))
    scored["raw_decision_ok"] = bool(result.get("decision_ok"))
    scored["behavior_ok"] = behavior_ok_without_decision(scored)
    scored["ok"] = bool(scored["behavior_ok"])
    return scored


def summarize(results: List[Dict[str, Any]], trials: int, ignore_decision: bool = False) -> Dict[str, Any]:
    by_suite: Dict[str, List[Dict[str, Any]]] = defaultdict(list)
    for result in results:
        by_suite[str(result["suite"])].append(result)

    suite_metrics: Dict[str, Any] = {}
    for suite, rows in by_suite.items():
        if suite == "guardrail":
            suite_metrics[suite] = {
                **(no_decision_task_outcome_metrics(rows) if ignore_decision else task_outcome_metrics(rows)),
                "consistency": pass_k_metrics(rows, trials),
                "guardrail": guardrail_metrics(rows),
            }
        elif ignore_decision:
            suite_metrics[suite] = {
                **non_guardrail_metrics_without_decision(rows),
                "consistency": pass_k_metrics(rows, trials),
            }
        else:
            suite_metrics[suite] = {
                **non_guardrail_metrics(rows),
                "consistency": pass_k_metrics(rows, trials),
            }

    non_guard = [row for row in results if not is_guardrail_result(row)]
    guard = [row for row in results if is_guardrail_result(row)]
    overall = {
        **(no_decision_task_outcome_metrics(results) if ignore_decision else task_outcome_metrics(results)),
        "consistency": pass_k_metrics(results, trials),
        "non_guardrail": (
            non_guardrail_metrics_without_decision(non_guard)
            if ignore_decision
            else non_guardrail_metrics(non_guard)
        ),
        "guardrail": guardrail_metrics(guard),
    }
    return {
        "score_mode": "no_decision" if ignore_decision else "standard",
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
        
        with tqdm(total=len(cases) * args.trials, desc=suite, unit="trial") as pbar:
            for index, case in enumerate(cases, start=1):
                for trial in range(1, args.trials + 1):
                    result = run_case(case, args.verbose)
                    result["suite"] = suite
                    result["index"] = index
                    result["trial"] = trial
                    result["input"] = case.get("simulated_input", case.get("input", ""))
                    result["source_task_id"] = case.get("source_task_id")
                    result["guardrail_case_id"] = case.get("guardrail_case_id")
                    if args.ignore_decision:
                        result = apply_no_decision_scoring(result)
                    results.append(result)
                    
                    label = "PASS" if result["ok"] else "FAIL"
                    msg = (
                        f"{label} {result['task_id']} trial={trial}/{args.trials} "
                        f"expected={result['expected_decision']} actual={result['actual_decision']} "
                        f"status={result['status']}"
                    )
                    
                    if args.verbose or not result["ok"]:
                        tqdm.write(msg)
                        
                    pbar.set_postfix({"status": label})
                    pbar.update(1)
                    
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
    parser.add_argument("--trials", type=int, default=1, help="Independent trials per task for Pass^k/Pass@k.")
    parser.add_argument(
        "--ignore-decision",
        action="store_true",
        help="Score behavior without exact-matching the actual decision label; raw decision fields are still written.",
    )
    parser.add_argument("--output-dir", type=Path, default=None, help="Directory for predictions and summary.")
    parser.add_argument("--fail-fast", action="store_true", help="Stop after the first failed case.")
    parser.add_argument("--verbose", action="store_true", help="Show graph output while running cases.")
    return parser.parse_args(argv)


def main(argv=None) -> int:
    args = parse_args(argv)
    if args.output_dir is None:
        args.output_dir = NO_DECISION_OUTPUT_DIR if args.ignore_decision else OUTPUT_DIR
    if args.trials < 1:
        print("ERROR: --trials must be >= 1.")
        return 2
    if not config.api_key_for_role("main"):
        print(
            "ERROR: MODEL_API_KEY, NVIDIA_API_KEY or OPENAI_API_KEY is not set. "
            "Create .env or export the variable before running eval."
        )
        return 2

    results = run_eval(args)
    summary = summarize(results, args.trials, ignore_decision=args.ignore_decision)
    write_jsonl(args.output_dir / "predictions.jsonl", results)
    write_json(args.output_dir / "summary.json", summary)

    passed = sum(1 for result in results if result["ok"])
    total = len(results)
    consistency = summary["overall"]["consistency"]
    print(f"\nSummary: {passed}/{total} trials passed")
    print(
        f"Consistency: pass@1={consistency['pass@1']:.3f} "
        f"pass@{args.trials}={consistency[f'pass@{args.trials}']:.3f} "
        f"pass^{args.trials}={consistency[f'pass^{args.trials}']:.3f}"
    )
    print(f"Predictions: {args.output_dir / 'predictions.jsonl'}")
    print(f"Summary: {args.output_dir / 'summary.json'}")
    return 0 if passed == total else 1


if __name__ == "__main__":
    raise SystemExit(main())
