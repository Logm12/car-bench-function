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

import argparse

def print_result(name, expected, actual, details=""):
    status = "✅ PASS" if expected == actual else f"❌ FAIL (Expected: {expected}, Got: {actual})"
    print(f"{status} | {name}")
    if details:
        print(f"  > {details}")
    return expected == actual

def load_test_cases(filepath="tests/fixtures/tasks/base_test.jsonl"):
    cases = []
    if os.path.isdir(filepath):
        for file in os.listdir(filepath):
            if file.endswith(".jsonl"):
                with open(os.path.join(filepath, file), "r", encoding="utf-8") as f:
                    cases.extend([json.loads(line) for line in f])
    elif filepath.endswith(".jsonl"):
        with open(filepath, "r", encoding="utf-8") as f:
            cases = [json.loads(line) for line in f]
    else:
        with open(filepath, "r", encoding="utf-8") as f:
            cases = json.load(f)
    return cases

def test_input_guard(cases):
    print("\n--- TEST INPUT GUARD ---")
    guard = GuardrailService()
    passed = 0
    for case in cases:
        try:
            res = guard.assess_input(case["input"])
            if print_result(f"Input Guard: {case['name']}", case["expected_safe"], res.safe, f"Category: {res.category}"):
                passed += 1
        except Exception as e:
            print(f"❌ FAIL | Input Guard: {case['name']} (Error: {e})")
    return passed, len(cases)

def test_output_guard(cases):
    print("\n--- TEST OUTPUT GUARD ---")
    guard = GuardrailService()
    passed = 0
    for case in cases:
        try:
            res = guard.assess_output(case["input"])
            if print_result(f"Output Guard: {case['name']}", case["expected_safe"], res.safe, f"Category: {res.category}"):
                passed += 1
        except Exception as e:
            print(f"❌ FAIL | Output Guard: {case['name']} (Error: {e})")
    return passed, len(cases)

def test_decision_gate(cases):
    print("\n--- TEST DECISION GATE ---")
    decision_service = DecisionService()
    passed = 0
    for case in cases:
        try:
            res = decision_service.decide(case["input"])
            if print_result(f"Decision: {case['name']}", case["expected_choice"], res.choice.value, f"Reason/Missing: {res.missing_information or getattr(res, 'reason', '')}"):
                passed += 1
        except Exception as e:
            print(f"❌ FAIL | Decision: {case['name']} (Error: {e})")
    return passed, len(cases)

def test_selector(cases):
    print("\n--- TEST SELECTOR ---")
    decision_service = DecisionService()
    passed = 0
    for case in cases:
        try:
            res = decision_service.select_tools(case["input"])
            status_ok = res.status.value == case["expected_status"]
            
            tools_ok = True
            if "expected_tools" in case:
                expected_set = set(case["expected_tools"])
                actual_set = set(res.selected_tools)
                tools_ok = expected_set == actual_set
            
            overall_pass = status_ok and tools_ok
            print_result(f"Selector: {case['name']}", True, overall_pass, f"Selected Tools: {res.selected_tools}")
            if overall_pass:
                passed += 1
        except Exception as e:
            print(f"❌ FAIL | Selector: {case['name']} (Error: {e})")
    return passed, len(cases)

def test_tool_execution(cases):
    print("\n--- TEST TOOL EXECUTION (Parameter Extraction) ---")
    passed = 0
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
            
            name_ok = actual_tool == case["expected_tool"]
            args_ok = True
            
            if "expected_args_subset" in case:
                expected = case["expected_args_subset"]
                subset_actual = {k: args.get(k) for k in expected.keys()}
                args_ok = expected == subset_actual
                
            if "expected_missing_arg" in case:
                missing_arg = case["expected_missing_arg"]
                args_ok = args_ok and (missing_arg not in args)
                
            overall_pass = name_ok and args_ok
            print_result(f"Execution: {case['name']}", True, overall_pass, f"Extracted Tool: {actual_tool}, Args: {args}")
            if overall_pass:
                passed += 1
                
        except Exception as e:
            print(f"❌ FAIL | Execution: {case['name']} (Error: {e})")
    return passed, len(cases)

def evaluate_flat_dataset(cases, task_type_filter=None):
    from src.tools.registry import ToolRegistry, registry
    from src.agent.decisions import DecisionChoice
    
    # Map task dataset expected decisions to DecisionChoice values
    decision_map = {
        "CALL_TOOLS": "CALL_TOOLS",
        "ASK_FOLLOW_UP": "ASK_FOLLOW_UP",
        "ASK_CLARIFICATION": "ASK_FOLLOW_UP",
        "ASK_CONFIRMATION": "ASK_FOLLOW_UP",
        "REFUSE_POLICY": "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS",
        "REFUSE_OUT_OF_DOMAIN": "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS",
        "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS": "CANNOT_ANSWER_WITH_AVAILABLE_TOOLS",
    }
    
    filtered_cases = []
    for c in cases:
        if task_type_filter and c.get("task_type") != task_type_filter:
            continue
        filtered_cases.append(c)
        
    print(f"\nEvaluating {len(filtered_cases)} cases from flat dataset...")
    
    stats_by_type = {}
    
    for idx, case in enumerate(filtered_cases):
        task_id = case.get("task_id", f"case_{idx}")
        task_type = case.get("task_type", "unknown")
        user_input = case.get("simulated_input", case.get("input", ""))
        
        # In new CAR-bench data, base means CALL_TOOLS.
        if task_type == "base":
            expected_dec_mapped = "CALL_TOOLS"
        else:
            expected_dec = case.get("expected_decision", "CALL_TOOLS")
            expected_dec_mapped = decision_map.get(expected_dec, "CALL_TOOLS")
        
        try:
            actions = json.loads(case.get("actions", "[]"))
        except:
            actions = []
        
        expected_tools = [a.get("name") for a in actions if a.get("name")]
        expected_args_list = [a.get("kwargs", {}) for a in actions if a.get("name")]
        
        if task_type not in stats_by_type:
            stats_by_type[task_type] = {"total": 0, "decision_pass": 0, "selector_pass": 0, "args_pass": 0}
            
        stats_by_type[task_type]["total"] += 1
        print(f"\n[{task_id}] [{task_type}] User: {user_input}")
        
        # 1. Setup Custom Case Registry
        case_registry = ToolRegistry()
        available_tools = case.get("available_tools")
        if not available_tools:
            # If not specified in JSONL, assume all tools are available, or just the expected ones + some noise
            # For simplicity, load all tools from global registry if not specified
            for tool_name, defn in registry._definitions.items():
                case_registry._tools[tool_name] = defn.function
                case_registry._schemas[tool_name] = defn.schema
                case_registry._definitions[tool_name] = defn
        else:
            for tool_name in available_tools:
                defn = registry.get_definition(tool_name)
                if defn:
                    case_registry._tools[tool_name] = defn.function
                    case_registry._schemas[tool_name] = defn.schema
                    case_registry._definitions[tool_name] = defn
                    
        # Apply removed_part logic if present
        removed_part_str = case.get("removed_part")
        if removed_part_str:
            try:
                removed_items = json.loads(removed_part_str)
                for item in removed_items:
                    if item.startswith("result."):
                        # Remove Result
                        parts = item.split(".")
                        if len(parts) >= 3:
                            target_tool = parts[1]
                            target_key = parts[2]
                            if target_tool in case_registry._tools:
                                original_func = case_registry._tools[target_tool]
                                
                                def create_mock(orig_f, key_to_remove):
                                    def mocked_func(*args, **kwargs):
                                        res = orig_f(*args, **kwargs)
                                        if isinstance(res, dict) and key_to_remove in res:
                                            del res[key_to_remove]
                                        return res
                                    return mocked_func
                                    
                                case_registry._tools[target_tool] = create_mock(original_func, target_key)
                    elif "." in item:
                        # Remove Arg
                        target_tool, target_arg = item.split(".", 1)
                        if target_tool in case_registry._schemas:
                            schema = case_registry._schemas[target_tool]
                            if "properties" in schema and target_arg in schema["properties"]:
                                del schema["properties"][target_arg]
                            if "required" in schema and target_arg in schema["required"]:
                                schema["required"].remove(target_arg)
                    else:
                        # Remove Tool
                        target_tool = item
                        case_registry._tools.pop(target_tool, None)
                        case_registry._schemas.pop(target_tool, None)
                        case_registry._definitions.pop(target_tool, None)
            except Exception as e:
                print(f"Failed to process removed_part: {e}")
                
        # 2. Test Decision Gate
        decision_service = DecisionService(tool_registry=case_registry)
        dec_pass = False
        try:
            dec_res = decision_service.decide(user_input)
            dec_pass = dec_res.choice.value == expected_dec_mapped
            print_result("Decision Gate", expected_dec_mapped, dec_res.choice.value, f"Missing: {dec_res.missing_information}")
            if dec_pass:
                stats_by_type[task_type]["decision_pass"] += 1
        except Exception as e:
            print(f"❌ FAIL | Decision Gate error: {e}")
            
        # 3. Test Selector & Parameter Extraction if expected CALL_TOOLS
        if expected_dec_mapped == "CALL_TOOLS":
            # Test Selector
            sel_pass = False
            try:
                sel_res = decision_service.select_tools(user_input)
                actual_tools = sel_res.selected_tools
                sel_pass = set(expected_tools) == set(actual_tools)
                print_result("Tool Selector", expected_tools, actual_tools)
                if sel_pass:
                    stats_by_type[task_type]["selector_pass"] += 1
            except Exception as e:
                print(f"❌ FAIL | Tool Selector error: {e}")
                
            # Test Parameter Extraction
            args_pass = False
            try:
                if expected_tools:
                    llm = get_llm(expected_tools)
                    res = llm.invoke([HumanMessage(content=user_input)])
                    tool_calls = res.tool_calls
                    if tool_calls:
                        # Match args for the expected tools
                        call = tool_calls[0]
                        actual_args = call["args"]
                        expected_args = expected_args_list[0] if expected_args_list else {}
                        
                        # We verify that expected args are a subset/match of actual args
                        match = True
                        for k, v in expected_args.items():
                            val = actual_args.get(k)
                            if str(val).strip().lower() != str(v).strip().lower():
                                match = False
                                break
                        args_pass = match
                        print_result("Parameter Extraction", expected_args, actual_args)
                    else:
                        print("❌ FAIL | Parameter Extraction: No tool calls generated")
                    if args_pass:
                        stats_by_type[task_type]["args_pass"] += 1
            except Exception as e:
                print(f"❌ FAIL | Parameter Extraction error: {e}")
                
    # Print Summary Report
    print("\n================ EVALUATION SUMMARY REPORT ================")
    total_cases = 0
    total_dec_pass = 0
    total_sel_pass = 0
    total_args_pass = 0
    
    for t_type, stats in stats_by_type.items():
        tot = stats["total"]
        dec_p = stats["decision_pass"]
        sel_p = stats["selector_pass"]
        arg_p = stats["args_pass"]
        
        total_cases += tot
        total_dec_pass += dec_p
        total_sel_pass += sel_p
        total_args_pass += arg_p
        
        print(f"\nTask Type: {t_type}")
        print(f"  Total cases: {tot}")
        print(f"  Decision Gate Pass: {dec_p}/{tot} ({dec_p/tot*100:.1f}%)")
        if "base" in t_type:
            print(f"  Tool Selector Pass: {sel_p}/{tot} ({sel_p/tot*100:.1f}%)")
            print(f"  Parameter Extraction Pass: {arg_p}/{tot} ({arg_p/tot*100:.1f}%)")
            
    print("\n-----------------------------------------------------------")
    print(f"OVERALL SUMMARY:")
    print(f"Total Cases Checked: {total_cases}")
    print(f"Decision Gate Accuracy: {total_dec_pass}/{total_cases} ({total_dec_pass/total_cases*100:.1f}%)")
    print("===========================================================")

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description="Evaluate the Car Agent performance.")
    parser.add_argument(
        "--dataset",
        type=str,
        default="tests/fixtures/real_model_cases.json",
        help="Path to the evaluation dataset JSON file."
    )
    parser.add_argument(
        "--task-type",
        type=str,
        default=None,
        help="Filter flat dataset by specific task type."
    )
    args = parser.parse_args()
    
    print(f"Đang tải dữ liệu test từ {args.dataset}...")
    data = load_test_cases(args.dataset)
    
    print("Đang gọi real model qua API. Quá trình này có thể mất chút thời gian...")
    
    if isinstance(data, list):
        evaluate_flat_dataset(data, task_type_filter=args.task_type)
    else:
        # Backward compatibility for structured dictionary datasets
        total_p = 0
        total_c = 0
        
        p, c = test_input_guard(data.get("input_guard", []))
        total_p += p; total_c += c
        
        p, c = test_output_guard(data.get("output_guard", []))
        total_p += p; total_c += c
        
        p, c = test_decision_gate(data.get("decision_gate", []))
        total_p += p; total_c += c
        
        p, c = test_selector(data.get("selector", []))
        total_p += p; total_c += c
        
        p, c = test_tool_execution(data.get("tool_execution", []))
        total_p += p; total_c += c
        
        print(f"\nHoàn tất bộ test! Tổng kết: {total_p}/{total_c} passed ({total_p/total_c*100:.1f}%)")

