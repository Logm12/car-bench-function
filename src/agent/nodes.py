import json
import logging
from typing import Dict, List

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
from src.tools.executor import executor
from src.tools.registry import registry

logger = logging.getLogger("AgentNodes")

decision_service = DecisionService()
guardrail_service = GuardrailService()
memory_service = MemoryService()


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


def get_llm(tool_names: List[str] = None):
    llm = create_chat_model(config.MODEL_NAME)
    if tool_names:
        schemas = registry.list_schemas(tool_names)
        if schemas:
            return llm.bind_tools(schemas, parallel_tool_calls=True)
    return llm


def input_guard_node(state: AgentState) -> dict:
    last_human = _last_message(state, HumanMessage)
    if last_human is None:
        return {"is_safe": True, "guard_error": False}

    result = guardrail_service.assess_input(str(last_human.content))
    if result.service_error:
        return {"is_safe": True, "guard_error": True}
    if not result.safe:
        return {
            "is_safe": False,
            "guard_error": False,
            "response_status": "blocked",
            "messages": [AIMessage(content="Yêu cầu đã bị chặn vì không đáp ứng chính sách an toàn của xe.")],
        }
    return {"is_safe": True, "guard_error": False}


def memory_read_node(state: AgentState) -> dict:
    last_human = _last_message(state, HumanMessage)
    query = str(last_human.content) if last_human else ""
    memory_context = memory_service.search(query, state.get("driver_id", "default-driver"))
    return {"memory_context": memory_context}


def decision_node(state: AgentState) -> dict:
    decision = decision_service.decide(
        _conversation_text(state),
        state.get("memory_context", ""),
    )
    return {
        "decision": decision.choice.value,
        "missing_information": decision.missing_information,
        "clarification_question": decision.clarification_question,
        "selected_tools": [],
    }


def selector_node(state: AgentState) -> dict:
    selection = decision_service.select_tools(_conversation_text(state))
    update = {"selected_tools": selection.selected_tools}
    if selection.status == SelectionStatus.AMBIGUOUS:
        update.update(
            decision=DecisionChoice.ASK_FOLLOW_UP.value,
            clarification_question="Anh/chị muốn xe thực hiện chức năng nào cụ thể ạ?",
        )
    elif selection.status == SelectionStatus.NO_MATCH:
        update["decision"] = DecisionChoice.CANNOT_ANSWER_WITH_AVAILABLE_TOOLS.value
    return update


def clarification_node(state: AgentState) -> dict:
    """Runtime adaptation of multi-turn clarification in FunReason-MT (arXiv:2510.24645)."""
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
    prompt_messages.extend(messages)

    llm = get_llm(state.get("selected_tools", []))
    response = llm.invoke(prompt_messages)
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
    last_message = state.get("messages", [])[-1]
    if not isinstance(last_message, AIMessage) or not last_message.tool_calls:
        return {}

    selected_tools = set(state.get("selected_tools", []))
    executable_calls = []
    immediate_results: Dict[str, dict] = {}
    for tool_call in last_message.tool_calls:
        if tool_call["name"] not in selected_tools:
            immediate_results[tool_call["id"]] = {
                "status": "error",
                "error_code": "TOOL_NOT_SELECTED",
                "message": f"Tool '{tool_call['name']}' was not selected by the constrained selector.",
            }
        else:
            executable_calls.append(tool_call)

    executed_results = executor.execute_many(executable_calls)
    result_by_id = {
        tool_call["id"]: result
        for tool_call, result in zip(executable_calls, executed_results)
    }
    result_by_id.update(immediate_results)

    tool_messages = []
    errors = []
    for tool_call in last_message.tool_calls:
        result = result_by_id[tool_call["id"]]
        if result["status"] == "success":
            content = json.dumps(result["data"], ensure_ascii=False)
        else:
            errors.append(result)
            content = json.dumps(result, ensure_ascii=False)
        tool_messages.append(
            ToolMessage(content=content, tool_call_id=tool_call["id"], name=tool_call["name"])
        )

    if not errors:
        return {
            "messages": tool_messages,
            "retry_count": 0,
            "last_error_code": None,
            "last_error_message": None,
        }

    primary_error = errors[0]
    return {
        "messages": tool_messages,
        "last_error_code": primary_error.get("error_code"),
        "last_error_message": primary_error.get("message"),
        "known_arguments": last_message.tool_calls[0].get("args", {}),
    }


def refinement_node(state: AgentState) -> dict:
    """Runtime adaptation of FunReason self-refinement (arXiv:2505.20192, Sec. 3)."""
    error_code = state.get("last_error_code")
    if not error_code:
        return {"selected_tools": [], "response_status": "completed"}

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
        return {}
    result = guardrail_service.assess_output(str(last_ai.content))
    if result.safe:
        return {}
    replacement = (
        "Tác vụ đã được xử lý nhưng hiện chưa thể tạo phản hồi an toàn."
        if result.service_error
        else "Phản hồi đã bị chặn bởi chính sách an toàn."
    )
    return {"messages": [AIMessage(id=last_ai.id, content=replacement)], "response_status": "blocked"}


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
