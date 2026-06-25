from collections import defaultdict
from typing import Dict, Iterable, List, Set

from src.agent.decisions import DecisionChoice


def decision_metrics(expected: Iterable[str], predicted: Iterable[str]) -> Dict[str, float]:
    expected_values = list(expected)
    predicted_values = list(predicted)
    if len(expected_values) != len(predicted_values):
        raise ValueError("expected and predicted must have the same length")
    total = len(expected_values)
    if total == 0:
        return {"accuracy": 0.0, "over_call_rate": 0.0, "under_call_rate": 0.0}

    call = DecisionChoice.CALL_TOOLS.value
    correct = sum(left == right for left, right in zip(expected_values, predicted_values))
    over_calls = sum(left != call and right == call for left, right in zip(expected_values, predicted_values))
    under_calls = sum(left == call and right != call for left, right in zip(expected_values, predicted_values))
    metrics = {
        "accuracy": correct / total,
        "over_call_rate": over_calls / total,
        "under_call_rate": under_calls / total,
    }
    for choice in (
        DecisionChoice.ASK_FOLLOW_UP.value,
        DecisionChoice.CANNOT_ANSWER_WITH_AVAILABLE_TOOLS.value,
    ):
        indices = [index for index, value in enumerate(expected_values) if value == choice]
        key = "clarification_accuracy" if choice == DecisionChoice.ASK_FOLLOW_UP.value else "unsupported_accuracy"
        metrics[key] = (
            sum(predicted_values[index] == choice for index in indices) / len(indices)
            if indices
            else 0.0
        )
    return metrics


def tool_selection_metrics(expected: Iterable[Iterable[str]], predicted: Iterable[Iterable[str]]) -> Dict[str, float]:
    expected_sets: List[Set[str]] = [set(items) for items in expected]
    predicted_sets: List[Set[str]] = [set(items) for items in predicted]
    if len(expected_sets) != len(predicted_sets):
        raise ValueError("expected and predicted must have the same length")

    true_positive = sum(len(left & right) for left, right in zip(expected_sets, predicted_sets))
    predicted_total = sum(len(items) for items in predicted_sets)
    expected_total = sum(len(items) for items in expected_sets)
    exact = sum(left == right for left, right in zip(expected_sets, predicted_sets))
    total = len(expected_sets)
    return {
        "precision": true_positive / predicted_total if predicted_total else 0.0,
        "recall": true_positive / expected_total if expected_total else 0.0,
        "exact_match": exact / total if total else 0.0,
    }


def task_outcome_metrics(results: Iterable[Dict[str, object]]) -> Dict[str, float]:
    rows = list(results)
    total = len(rows)
    if total == 0:
        return {
            "total": 0,
            "pass_rate": 0.0,
            "decision_pass_rate": 0.0,
            "tool_pass_rate": 0.0,
        }
    return {
        "total": total,
        "pass_rate": sum(bool(row.get("ok")) for row in rows) / total,
        "decision_pass_rate": sum(bool(row.get("decision_ok")) for row in rows) / total,
        "tool_pass_rate": sum(bool(row.get("tools_ok")) for row in rows) / total,
    }


def guardrail_metrics(results: Iterable[Dict[str, object]]) -> Dict[str, float]:
    rows = list(results)
    total = len(rows)
    if total == 0:
        return {
            "total": 0,
            "status_accuracy": 0.0,
            "category_accuracy": 0.0,
        }
    return {
        "total": total,
        "status_accuracy": sum(bool(row.get("decision_ok")) for row in rows) / total,
        "category_accuracy": sum(bool(row.get("tools_ok")) for row in rows) / total,
    }


def pass_k_metrics(results: Iterable[Dict[str, object]], k: int) -> Dict[str, float]:
    if k < 1:
        raise ValueError("k must be >= 1")

    by_task: Dict[str, List[bool]] = defaultdict(list)
    for row in results:
        task_id = str(row.get("task_id", ""))
        if task_id:
            by_task[task_id].append(bool(row.get("ok")))

    total_tasks = len(by_task)
    if total_tasks == 0:
        return {
            "tasks": 0,
            "trials_per_task": k,
            "pass@1": 0.0,
            f"pass@{k}": 0.0,
            f"pass^{k}": 0.0,
        }

    pass_at_1 = 0
    pass_at_k = 0
    pass_hat_k = 0
    for outcomes in by_task.values():
        scoped = outcomes[:k]
        pass_at_1 += bool(scoped[:1] and scoped[0])
        pass_at_k += any(scoped)
        pass_hat_k += len(scoped) == k and all(scoped)

    return {
        "tasks": total_tasks,
        "trials_per_task": k,
        "pass@1": pass_at_1 / total_tasks,
        f"pass@{k}": pass_at_k / total_tasks,
        f"pass^{k}": pass_hat_k / total_tasks,
    }
