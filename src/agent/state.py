from typing import Annotated, Any, Dict, List, Optional, TypedDict

from langchain_core.messages import BaseMessage
from langgraph.graph.message import add_messages


class AgentState(TypedDict, total=False):
    messages: Annotated[List[BaseMessage], add_messages]
    driver_id: str
    thread_id: str
    is_safe: bool
    guard_error: bool
    input_guard: Dict[str, Any]
    output_guard: Dict[str, Any]
    memory_context: str
    decision: str
    decision_output: Dict[str, Any]
    selected_tools: List[str]
    selected_tools_trace: List[str]
    selector_output: Dict[str, Any]
    selection_status: str
    missing_information: List[str]
    clarification_question: Optional[str]
    pending_intent: Optional[Dict[str, Any]]
    known_arguments: Dict[str, Any]
    confirmation: Optional[bool]
    retry_count: int
    last_error_code: Optional[str]
    last_error_message: Optional[str]
    response_status: str
    disabled_tools: List[str]
    executed_tool_calls: List[Dict[str, Any]]
    vehicle_state: Dict[str, Any]
