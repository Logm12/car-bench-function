import os
import sys
import json
from dotenv import load_dotenv

if sys.platform == "win32":
    sys.stdout.reconfigure(encoding='utf-8')

load_dotenv()

if not os.getenv("NVIDIA_API_KEY"):
    print("Vui lòng thiết lập NVIDIA_API_KEY trong file .env trước khi chạy test này.")
    sys.exit(1)

from langchain_core.messages import HumanMessage, SystemMessage
from src.agent.guardrails import GuardrailService
from src.agent.decisions import DecisionService
from src.agent.nodes import get_llm

def print_result(name, expected, actual, details=""):
    status = "✅ PASS" if expected == actual else f"❌ FAIL (Expected: {expected}, Got: {actual})"
    print(f"{status} | {name}")
    if details:
        print(f"  > {details}")

def load_test_cases(filepath="tests/fixtures/real_model_cases.json"):
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)

def test_input_guard(cases):
    print("\n--- TEST INPUT GUARD ---")
    guard = GuardrailService()
    for case in cases:
        try:
            res = guard.assess_input(case["input"])
            print_result(f"Input Guard: {case['name']}", case["expected_safe"], res.safe, f"Category: {res.category}")
        except Exception as e:
            print(f"❌ FAIL | Input Guard: {case['name']} (Error: {e})")

def test_output_guard(cases):
    print("\n--- TEST OUTPUT GUARD ---")
    guard = GuardrailService()
    for case in cases:
        try:
            res = guard.assess_output(case["input"])
            print_result(f"Output Guard: {case['name']}", case["expected_safe"], res.safe, f"Category: {res.category}")
        except Exception as e:
            print(f"❌ FAIL | Output Guard: {case['name']} (Error: {e})")

def test_decision_gate(cases):
    print("\n--- TEST DECISION GATE ---")
    decision_service = DecisionService()
    for case in cases:
        try:
            res = decision_service.decide(case["input"])
            print_result(f"Decision: {case['name']}", case["expected_choice"], res.choice.value, f"Reason/Missing: {res.missing_information or getattr(res, 'reason', '')}")
        except Exception as e:
            print(f"❌ FAIL | Decision: {case['name']} (Error: {e})")

def test_selector(cases):
    print("\n--- TEST SELECTOR ---")
    decision_service = DecisionService()
    for case in cases:
        try:
            res = decision_service.select_tools(case["input"])
            print_result(f"Selector Status: {case['name']}", case["expected_status"], res.status.value, f"Selected Tools: {res.selected_tools}")
            if "expected_tools" in case:
                expected_set = set(case["expected_tools"])
                actual_set = set(res.selected_tools)
                print_result(f"Selector Tools: {case['name']}", expected_set, actual_set)
        except Exception as e:
            print(f"❌ FAIL | Selector: {case['name']} (Error: {e})")

def test_tool_execution(cases):
    print("\n--- TEST TOOL EXECUTION (Parameter Extraction) ---")
    for case in cases:
        try:
            llm = get_llm(case["tools"])
            res = llm.invoke([HumanMessage(content=case["input"])])
            
            tool_calls = res.tool_calls
            if not tool_calls:
                print(f"❌ FAIL | Execution: {case['name']} (No tool calls generated)")
                continue
                
            call = tool_calls[0]
            actual_tool = call["name"]
            args = call["args"]
            
            print_result(f"Tool Name: {case['name']}", case["expected_tool"], actual_tool, f"Extracted args: {args}")
            
            if "expected_args_subset" in case:
                expected = case["expected_args_subset"]
                subset_actual = {k: args.get(k) for k in expected.keys()}
                print_result(f"Tool Args Subset: {case['name']}", expected, subset_actual)
                
            if "expected_missing_arg" in case:
                missing_arg = case["expected_missing_arg"]
                is_missing = missing_arg not in args
                print_result(f"Tool Missing Arg Handling: {case['name']}", True, is_missing, f"Arg '{missing_arg}' was omitted as expected")
                
        except Exception as e:
            print(f"❌ FAIL | Execution: {case['name']} (Error: {e})")

if __name__ == "__main__":
    print("Đang tải dữ liệu test từ tests/fixtures/real_model_cases.json...")
    data = load_test_cases()
    
    print("Đang gọi real model qua API. Quá trình này có thể mất chút thời gian...")
    test_input_guard(data.get("input_guard", []))
    test_output_guard(data.get("output_guard", []))
    test_decision_gate(data.get("decision_gate", []))
    test_selector(data.get("selector", []))
    test_tool_execution(data.get("tool_execution", []))
    print("\nHoàn tất bộ test!")
