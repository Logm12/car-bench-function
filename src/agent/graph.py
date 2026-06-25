"""MRKL-style modular orchestration graph for the car assistant runtime."""

from langchain_core.messages import AIMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, StateGraph

from src.agent.decisions import DecisionChoice
from src.agent.nodes import (
    agent_node,
    clarification_node,
    confirmation_node,
    decision_node,
    input_guard_node,
    memory_read_node,
    memory_write_node,
    output_guard_node,
    refinement_node,
    selector_node,
    tool_node,
    unsupported_node,
)
from src.agent.state import AgentState


def route_after_input_guard(state: AgentState):
    return "safe" if state.get("is_safe", False) else "blocked"


def route_after_decision(state: AgentState):
    routes = {
        DecisionChoice.CALL_TOOLS.value: "selector",
        DecisionChoice.ANSWER_DIRECTLY.value: "agent",
        DecisionChoice.ASK_FOLLOW_UP.value: "clarification",
        DecisionChoice.CANNOT_ANSWER_WITH_AVAILABLE_TOOLS.value: "unsupported",
    }
    return routes.get(state.get("decision"), "clarification")


def route_after_selector(state: AgentState):
    if state.get("selected_tools"):
        return "agent"
    if state.get("decision") == DecisionChoice.CANNOT_ANSWER_WITH_AVAILABLE_TOOLS.value:
        return "unsupported"
    return "clarification"


def route_after_agent(state: AgentState):
    messages = state.get("messages", [])
    if messages and isinstance(messages[-1], AIMessage) and messages[-1].tool_calls:
        return "confirmation"
    return "output_guard"


def route_after_confirmation(state: AgentState):
    if state.get("response_status") == "blocked":
        return "output_guard"
    return "tools" if state.get("confirmation") else "agent"


def route_after_refinement(state: AgentState):
    if state.get("response_status") == "completed":
        return "output_guard"
    if state.get("decision") == DecisionChoice.ASK_FOLLOW_UP.value:
        return "clarification"
    if state.get("decision") == "REDECIDE":
        return "decision"
    return "agent"


workflow = StateGraph(AgentState)
workflow.add_node("input_guard", input_guard_node)
workflow.add_node("memory_read", memory_read_node)
workflow.add_node("decision", decision_node)
workflow.add_node("selector", selector_node)
workflow.add_node("agent", agent_node)
workflow.add_node("clarification", clarification_node)
workflow.add_node("unsupported", unsupported_node)
workflow.add_node("confirmation", confirmation_node)
workflow.add_node("tools", tool_node)
workflow.add_node("refinement", refinement_node)
workflow.add_node("output_guard", output_guard_node)
workflow.add_node("memory_write", memory_write_node)

workflow.set_entry_point("input_guard")
workflow.add_conditional_edges(
    "input_guard",
    route_after_input_guard,
    {"safe": "memory_read", "blocked": "output_guard"},
)
workflow.add_edge("memory_read", "decision")
workflow.add_conditional_edges(
    "decision",
    route_after_decision,
    {
        "selector": "selector",
        "agent": "agent",
        "clarification": "clarification",
        "unsupported": "unsupported",
    },
)
workflow.add_conditional_edges(
    "selector",
    route_after_selector,
    {"agent": "agent", "clarification": "clarification", "unsupported": "unsupported"},
)
workflow.add_conditional_edges(
    "agent",
    route_after_agent,
    {"confirmation": "confirmation", "output_guard": "output_guard"},
)
workflow.add_conditional_edges(
    "confirmation",
    route_after_confirmation,
    {"tools": "tools", "agent": "agent", "output_guard": "output_guard"},
)
workflow.add_edge("tools", "refinement")
workflow.add_conditional_edges(
    "refinement",
    route_after_refinement,
    {"agent": "agent", "decision": "decision", "clarification": "clarification", "output_guard": "output_guard"},
)
workflow.add_edge("clarification", "output_guard")
workflow.add_edge("unsupported", "output_guard")
workflow.add_edge("output_guard", "memory_write")
workflow.add_edge("memory_write", END)

agent_app = workflow.compile(checkpointer=InMemorySaver())
