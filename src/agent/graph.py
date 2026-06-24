from langgraph.graph import StateGraph, END
from langchain_core.messages import AIMessage

from src.agent.state import AgentState
from src.agent.nodes import guardrail_node, agent_node, tool_node

def route_after_guardrail(state: AgentState):
    """Quyết định đi tiếp hay chặn lại sau Guardrail"""
    if not state.get("is_safe", True):
        return "unsafe"
    return "safe"

def route_after_agent(state: AgentState):
    """Quyết định gọi Tool hay trả lời người dùng"""
    messages = state.get("messages", [])
    if not messages:
        return "end"
        
    last_message = messages[-1]
    
    # Nếu có gọi hàm
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        # Nếu retry quá nhiều lần (ví dụ > 3), bắt buộc dừng để tránh tốn tiền
        if state.get("retry_count", 0) >= 3:
            return "end"
        return "tools"
        
    return "end"

# Khởi tạo Graph
workflow = StateGraph(AgentState)

# Thêm Nodes
workflow.add_node("guardrail", guardrail_node)
workflow.add_node("agent", agent_node)
workflow.add_node("tools", tool_node)

# Định nghĩa luồng chảy (Edges)
workflow.set_entry_point("guardrail")

# Tùy thuộc guardrail an toàn hay không
workflow.add_conditional_edges(
    "guardrail",
    route_after_guardrail,
    {
        "safe": "agent",
        "unsafe": END  # Cắt luồng ngay lập tức
    }
)

# Tùy thuộc Agent có gọi Tool hay không
workflow.add_conditional_edges(
    "agent",
    route_after_agent,
    {
        "tools": "tools",
        "end": END
    }
)

# Sau khi Tool chạy xong, bắt buộc quay lại Agent để đánh giá kết quả (Self-Refinement)
workflow.add_edge("tools", "agent")

# Compile thành ứng dụng
agent_app = workflow.compile()
