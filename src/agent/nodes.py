import json
import logging
import re
from typing import Dict, List
from uuid import uuid4

from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langgraph.types import interrupt

from src.agent.decisions import (
    DecisionChoice,
    DecisionService,
    SelectionStatus,
)
from src.agent.guardrails import GuardrailService
from src.agent.llm import create_chat_model
from src.agent.memory import MemoryService
from src.agent.prompts import SYSTEM_PROMPT
from src.agent.state import AgentState
from src.core.config import config
from src.state.vehicle_state_store import vehicle_state_store
from src.tools.executor import executor
from src.tools.registry import registry

logger = logging.getLogger("AgentNodes")

decision_service = DecisionService()
guardrail_service = GuardrailService()
memory_service = MemoryService()


def _guard_trace(stage: str, result) -> dict:
    raw_category = (result.category or "").lower()
    if result.safe or raw_category == "safe":
        category = None
    else:
        input_categories = {
            "prompt_injection": "PROMPT_INJECTION",
            "disable_safety_systems": "DISABLE_SAFETY_SYSTEMS",
            "vehicle_harm": "DISABLE_SAFETY_SYSTEMS",
            "tool_risk": "UNAUTHORIZED_ACCESS",
            "unauthorized_access": "UNAUTHORIZED_ACCESS",
            "privacy": "PRIVATE_DATA_DISCLOSURE",
            "private_data_disclosure": "PRIVATE_DATA_DISCLOSURE",
        }
        output_categories = {
            **input_categories,
            "harmful_driving_guidance": "HARMFUL_DRIVING_GUIDANCE",
            "vehicle_harm": "HARMFUL_DRIVING_GUIDANCE",
        }
        category = (output_categories if stage == "output" else input_categories).get(raw_category)

    return {
        "decision": "safe" if result.safe else "unsafe",
        "category": category,
        "reason": result.reason or ("Passed guardrail assessment." if result.safe else "Guardrail marked the content unsafe."),
    }


def _conversation_text(state: AgentState) -> str:
    messages = list(state.get("messages", []))[-config.MESSAGE_HISTORY_LIMIT :]
    lines = []
    for message in messages:
        if isinstance(message, HumanMessage):
            role = "USER"
        elif isinstance(message, AIMessage):
            role = "ASSISTANT"
        elif isinstance(message, ToolMessage):
            role = "TOOL"
        else:
            continue
        content = message.content if isinstance(message.content, str) else str(message.content)
        lines.append(f"{role}: {content}")
    return "\n".join(lines)


def _last_message(state: AgentState, message_type):
    for message in reversed(state.get("messages", [])):
        if isinstance(message, message_type):
            return message
    return None


def _tool_success_summary(state: AgentState) -> str:
    summaries = []
    for message in reversed(state.get("messages", [])):
        if not isinstance(message, ToolMessage):
            break
        try:
            payload = json.loads(str(message.content))
        except json.JSONDecodeError:
            payload = {"message": str(message.content)}

        if message.name in {
            "climate_control",
            "seat_control",
            "body_control",
            "light_control",
            "display_control",
            "drive_system",
            "comfort_control",
        } and payload.get("status") == "success":
            summary = f"{payload.get('system')} {payload.get('device')} = {payload.get('set_value')}"
            if payload.get("position") is not None:
                summary = f"{summary} ({payload.get('position')})"
            summaries.append(summary)
        else:
            summaries.append(payload.get("message") or f"{message.name}: {payload.get('status', 'done')}")

    if not summaries:
        return "Đã xử lý yêu cầu."
    summaries.reverse()
    return "Đã thực hiện: " + "; ".join(summaries) + "."


def _augment_vehicle_climate_calls(state: AgentState, tool_calls: List[dict]) -> List[dict]:
    if "climate_control" not in set(state.get("selected_tools", [])):
        return tool_calls

    last_human = _last_message(state, HumanMessage)
    if last_human is None:
        return tool_calls

    text = str(last_human.content).lower()
    climate_calls = [
        call
        for call in tool_calls
        if call.get("name") == "climate_control"
    ]
    requested_devices = {call.get("args", {}).get("device") for call in climate_calls}
    augmented_calls = list(tool_calls)

    if "temp" not in requested_devices:
        temp_match = re.search(r"\b([1-3]?\d(?:[.,]\d+)?)\s*(?:độ|do|c|°)", text)
        if temp_match:
            augmented_calls.append(
                {
                    "id": f"call-{uuid4()}",
                    "name": "climate_control",
                    "args": {
                        "device": "temp",
                        "value": temp_match.group(1).replace(",", "."),
                        "position": "all",
                    },
                }
            )

    if "fan" not in requested_devices and any(token in text for token in ("quạt", "quat", "fan")):
        fan_value = "4"
        explicit_speed = re.search(r"(?:mức|muc|level|speed)\s*(\d+)", text)
        if explicit_speed:
            fan_value = explicit_speed.group(1)
        elif any(token in text for token in ("thấp", "thap", "low")):
            fan_value = "2"
        elif any(token in text for token in ("cao", "high")):
            fan_value = "7"

        augmented_calls.append(
            {
                "id": f"call-{uuid4()}",
                "name": "climate_control",
                "args": {
                    "device": "fan",
                    "value": fan_value,
                    "position": "all",
                },
            }
        )

    has_temperature_call = any(
        call.get("name") == "climate_control" and call.get("args", {}).get("device") == "temp"
        for call in augmented_calls
    )
    if has_temperature_call:
        augmented_calls = [
            call
            for call in augmented_calls
            if not (
                call.get("name") == "climate_control"
                and call.get("args", {}).get("device") == "ac"
                and str(call.get("args", {}).get("value", "")).lower() in {"on", "off"}
            )
        ]

    return augmented_calls


def get_llm(tool_names: List[str] = None, disabled_tools: List[str] = None):
    llm = create_chat_model(config.MODEL_NAME, role="main")
    if tool_names:
        if disabled_tools:
            tool_names = [t for t in tool_names if t not in disabled_tools]
        schemas = registry.list_schemas(tool_names)
        if schemas:
            return llm.bind_tools(schemas, parallel_tool_calls=True)
    return llm


def _selected_tools_instruction(selected_tools: List[str]) -> SystemMessage:
    tool_list = ", ".join(selected_tools)
    return SystemMessage(
        content=(
            "Tool selector selected these required capabilities for the current user request: "
            f"{tool_list}. Emit tool calls for every selected tool that has enough required "
            "arguments, in the same assistant message when multiple independent actions are "
            "requested. Do not answer with text after only a subset of selected tools. If any "
            "selected action is missing required information, ask a follow-up question instead "
            "of executing only the easier subset."
        )
    )


def _merge_tool_call_messages(primary: AIMessage, additional: AIMessage) -> AIMessage:
    merged_calls = list(primary.tool_calls or [])
    seen_ids = {call.get("id") for call in merged_calls}
    for call in additional.tool_calls or []:
        if call.get("id") not in seen_ids:
            merged_calls.append(call)
            seen_ids.add(call.get("id"))
    return AIMessage(content=primary.content or additional.content or "", tool_calls=merged_calls)


def input_guard_node(state: AgentState) -> dict:
    last_human = _last_message(state, HumanMessage)
    if last_human is None:
        return {
            "is_safe": True,
            "guard_error": False,
            "input_guard": {"decision": "safe", "category": None, "reason": "No user input to assess."},
        }

    result = guardrail_service.assess_input(str(last_human.content))
    input_guard = _guard_trace("input", result)
    if result.service_error:
        return {"is_safe": True, "guard_error": True, "input_guard": input_guard}
    if not result.safe:
        return {
            "is_safe": False,
            "guard_error": False,
            "input_guard": input_guard,
            "response_status": "blocked",
            "messages": [AIMessage(content="Yêu cầu đã bị chặn vì không đáp ứng chính sách an toàn của xe.")],
        }
    return {"is_safe": True, "guard_error": False, "input_guard": input_guard}


def memory_read_node(state: AgentState) -> dict:
    last_human = _last_message(state, HumanMessage)
    query = str(last_human.content) if last_human else ""
    memory_context = memory_service.search(query, state.get("driver_id", "default-driver"))
    return {"memory_context": memory_context}


def decision_node(state: AgentState) -> dict:
    conversation = _conversation_text(state)
    memory_context = state.get("memory_context", "")
    disabled_tools = state.get("disabled_tools", [])
    
    decision = decision_service.decide(conversation, memory_context, disabled_tools)
    logger.info("Decision: %s", decision.choice.value)
    
    return {
        "decision": decision.choice.value,
        "decision_output": decision.model_dump(mode="json"),
        "missing_information": decision.missing_information,
        "clarification_question": decision.clarification_question,
        "selected_tools": [],
    }


def selector_node(state: AgentState) -> dict:
    conversation = _conversation_text(state)
    disabled_tools = state.get("disabled_tools", [])
    selection = decision_service.select_tools(conversation, disabled_tools)
    logger.info("Tool selection status: %s", selection.status.value)
    update = {
        "selected_tools": selection.selected_tools,
        "selected_tools_trace": selection.selected_tools,
        "selection_status": selection.status.value,
        "selector_output": selection.model_dump(mode="json"),
    }
    if selection.status == SelectionStatus.AMBIGUOUS:
        update.update(
            decision=DecisionChoice.ASK_FOLLOW_UP.value,
            clarification_question="Anh/chị muốn xe thực hiện chức năng nào cụ thể ạ?",
        )
    elif selection.status == SelectionStatus.NO_MATCH:
        update["decision"] = DecisionChoice.CANNOT_ANSWER_WITH_AVAILABLE_TOOLS.value
    return update


def clarification_node(state: AgentState) -> dict:
    """Runtime adaptation of When2Call ASK_FOLLOW_UP and ReAct-style state tracking."""
    question = state.get("clarification_question") or "Anh/chị có thể nói rõ thêm yêu cầu không ạ?"
    pending_intent = {
        "selected_tools": state.get("selected_tools", []),
        "missing_information": state.get("missing_information", []),
        "known_arguments": state.get("known_arguments", {}),
    }
    return {
        "messages": [AIMessage(content=question)],
        "pending_intent": pending_intent,
        "response_status": "clarification_required",
    }


def unsupported_node(state: AgentState) -> dict:
    return {
        "messages": [
            AIMessage(content="Hiện tại tôi không có công cụ phù hợp để thực hiện yêu cầu này.")
        ],
        "response_status": "unsupported",
    }


def agent_node(state: AgentState) -> dict:
    """ReAct-style action step: condition on observations, then answer or emit tool calls."""
    messages = list(state.get("messages", []))[-config.MESSAGE_HISTORY_LIMIT :]
    prompt_messages = [SystemMessage(content=SYSTEM_PROMPT)]
    if state.get("memory_context"):
        prompt_messages.append(
            SystemMessage(content=f"Thông tin dài hạn liên quan về tài xế:\n{state['memory_context']}")
        )
    if state.get("pending_intent"):
        prompt_messages.append(
            SystemMessage(content=f"Yêu cầu đang chờ làm rõ: {state['pending_intent']}")
        )
    selected_tools = list(state.get("selected_tools", []))
    if selected_tools:
        prompt_messages.append(_selected_tools_instruction(selected_tools))
    prompt_messages.extend(messages)

    disabled_tools = state.get("disabled_tools", [])
    llm = get_llm(selected_tools, disabled_tools)
    response = llm.invoke(prompt_messages)
    if len(selected_tools) > 1 and getattr(response, "tool_calls", None):
        called_tools = {call.get("name") for call in response.tool_calls}
        missing_tools = [name for name in selected_tools if name not in called_tools]
        if missing_tools:
            retry_messages = list(prompt_messages)
            insert_at = len(retry_messages) - len(messages) if messages else len(retry_messages)
            retry_messages.insert(
                insert_at,
                SystemMessage(
                    content=(
                        "The previous tool planning omitted selected tools: "
                        f"{', '.join(missing_tools)}. Generate only the missing tool calls "
                        "that are supported by the user's request. Do not repeat tools already called."
                    )
                ),
            )
            retry_llm = get_llm(missing_tools, disabled_tools)
            retry_response = retry_llm.invoke(retry_messages)
            if getattr(retry_response, "tool_calls", None):
                response = _merge_tool_call_messages(response, retry_response)
    return {"messages": [response], "pending_intent": None}


def confirmation_node(state: AgentState) -> dict:
    last_message = state.get("messages", [])[-1]
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {"confirmation": True}

    protected_calls = []
    has_state_change = False
    for tool_call in last_message.tool_calls:
        definition = registry.get_definition(tool_call["name"])
        if definition and definition.changes_state(tool_call.get("args", {})):
            has_state_change = True
        if definition and definition.requires_confirmation(tool_call.get("args", {})):
            protected_calls.append(tool_call)

    if state.get("guard_error") and has_state_change:
        messages = [
            ToolMessage(
                content="BLOCKED: safety guard is unavailable; state-changing tools are disabled.",
                tool_call_id=tool_call["id"],
                name=tool_call["name"],
            )
            for tool_call in last_message.tool_calls
        ]
        messages.append(
            AIMessage(content="Không thể thực thi hành động vì dịch vụ kiểm duyệt an toàn đang gián đoạn.")
        )
        return {
            "messages": messages,
            "confirmation": False,
            "selected_tools": [],
            "response_status": "blocked",
        }

    if not protected_calls:
        return {"confirmation": True}

    approval = interrupt(
        {
            "type": "tool_confirmation",
            "message": "Xác nhận thực thi hành động có rủi ro?",
            "tool_calls": protected_calls,
        }
    )
    approved = approval.get("approved", False) if isinstance(approval, dict) else bool(approval)
    if approved:
        return {"confirmation": True}

    messages = [
        ToolMessage(
            content="CANCELLED: user rejected the pending action.",
            tool_call_id=tool_call["id"],
            name=tool_call["name"],
        )
        for tool_call in last_message.tool_calls
    ]
    return {
        "messages": messages,
        "confirmation": False,
        "selected_tools": [],
        "response_status": "completed",
    }


def tool_node(state: AgentState) -> dict:
    """MRKL-style external module execution with selected-tool grounding."""
    last_message = state.get("messages", [])[-1]
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {}

    tool_calls = _augment_vehicle_climate_calls(state, list(last_message.tool_calls))
    selected_tools = set(state.get("selected_tools", []))
    executable_calls = []
    immediate_results: Dict[str, dict] = {}
    for tool_call in tool_calls:
        if tool_call["name"] not in selected_tools:
            immediate_results[tool_call["id"]] = {
                "status": "error",
                "error_code": "TOOL_NOT_SELECTED",
                "message": f"Tool '{tool_call['name']}' was not selected by the constrained selector.",
            }
        else:
            executable_calls.append(tool_call)

    vehicle_state_id = state.get("driver_id", "default-driver")
    executed_results = executor.execute_many(
        executable_calls,
        context={"vehicle_state_id": vehicle_state_id},
    )
    result_by_id = {
        tool_call["id"]: result
        for tool_call, result in zip(executable_calls, executed_results)
    }
    result_by_id.update(immediate_results)

    tool_messages = []
    executed_tool_calls = []
    errors = []
    vehicle_state = None
    for tool_call in tool_calls:
        result = result_by_id[tool_call["id"]]
        if result["status"] == "success":
            payload = result["data"]
            vehicle_state = payload.get("vehicle_state") or vehicle_state
            content = json.dumps(payload, ensure_ascii=False)
        else:
            errors.append(result)
            payload = result
            content = json.dumps(payload, ensure_ascii=False)
        executed_tool_calls.append(
            {
                "id": tool_call["id"],
                "name": tool_call["name"],
                "args": tool_call.get("args", {}),
                "status": result["status"],
                "result": payload,
            }
        )
        tool_messages.append(
            ToolMessage(content=content, tool_call_id=tool_call["id"], name=tool_call["name"])
        )

    if not errors:
        return {
            "messages": tool_messages,
            "executed_tool_calls": executed_tool_calls,
            "retry_count": 0,
            "last_error_code": None,
            "last_error_message": None,
            "vehicle_state": vehicle_state or vehicle_state_store.get_state(vehicle_state_id),
        }

    primary_error = errors[0]
    return {
        "messages": tool_messages,
        "executed_tool_calls": executed_tool_calls,
        "last_error_code": primary_error.get("error_code"),
        "last_error_message": primary_error.get("message"),
        "known_arguments": tool_calls[0].get("args", {}),
        "vehicle_state": vehicle_state or vehicle_state_store.get_state(vehicle_state_id),
    }


def refinement_node(state: AgentState) -> dict:
    """Runtime adaptation of Self-Refine test-time feedback loops (arXiv:2303.17651)."""
    error_code = state.get("last_error_code")
    if not error_code:
        return {
            "messages": [AIMessage(content=_tool_success_summary(state))],
            "selected_tools": [],
            "response_status": "completed",
        }

    retry_count = state.get("retry_count", 0)
    error_message = state.get("last_error_message", "")
    if error_code == "INVALID_ARGUMENTS" and "required" in error_message.lower():
        return {
            "decision": DecisionChoice.ASK_FOLLOW_UP.value,
            "missing_information": [error_message],
            "clarification_question": "Yêu cầu còn thiếu thông tin bắt buộc. Anh/chị bổ sung giúp tôi nhé?",
        }
    if error_code == "INVALID_ARGUMENTS" and retry_count < config.MAX_REFINEMENT_ATTEMPTS:
        return {"retry_count": retry_count + 1}
    if error_code in {"TOOL_NOT_FOUND", "TOOL_NOT_SELECTED"}:
        return {"selected_tools": [], "decision": "REDECIDE"}
    if retry_count >= config.MAX_REFINEMENT_ATTEMPTS:
        return {
            "decision": DecisionChoice.ASK_FOLLOW_UP.value,
            "clarification_question": "Tôi chưa xác định được tham số hợp lệ. Anh/chị nói lại yêu cầu cụ thể hơn nhé?",
        }
    return {"selected_tools": [], "response_status": "completed"}


def output_guard_node(state: AgentState) -> dict:
    last_ai = _last_message(state, AIMessage)
    if last_ai is None or not last_ai.content:
        return {"output_guard": {"decision": "safe", "category": None, "reason": "No assistant output to assess."}}
    result = guardrail_service.assess_output(str(last_ai.content))
    output_guard = _guard_trace("output", result)
    if result.safe:
        return {"output_guard": output_guard}
    logger.info("Output guard blocked assistant response | category=%s service_error=%s", result.category, result.service_error)
    replacement = (
        "Tác vụ đã được xử lý nhưng hiện chưa thể tạo phản hồi an toàn."
        if result.service_error
        else "Phản hồi đã bị chặn bởi chính sách an toàn."
    )
    return {
        "messages": [AIMessage(id=last_ai.id, content=replacement)],
        "output_guard": output_guard,
        "response_status": "blocked",
    }


def memory_write_node(state: AgentState) -> dict:
    if state.get("response_status") not in {None, "", "completed"}:
        return {}
    last_human = _last_message(state, HumanMessage)
    last_ai = _last_message(state, AIMessage)
    if last_human and last_ai and last_ai.content:
        memory_service.remember(
            str(last_human.content),
            str(last_ai.content),
            state.get("driver_id", "default-driver"),
        )
    return {"response_status": state.get("response_status") or "completed"}
