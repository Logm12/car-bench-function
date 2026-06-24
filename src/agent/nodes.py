import logging
from langchain_core.messages import AIMessage, ToolMessage, SystemMessage, HumanMessage
from langchain_openai import ChatOpenAI

from src.core.config import config
from src.agent.state import AgentState
from src.agent.prompts import SYSTEM_PROMPT, GUARDRAIL_PROMPT
from src.tools.registry import registry
from src.tools.executor import executor

logger = logging.getLogger("Nodes")

def get_llm():
    """Khởi tạo OpenAI Client kết nối tới NVIDIA NIM"""
    config.validate()
    
    # Sử dụng ChatOpenAI với base_url của NVIDIA
    llm = ChatOpenAI(
        api_key=config.NVIDIA_API_KEY,
        base_url=config.OPENAI_BASE_URL,
        model=config.MODEL_NAME,
        temperature=0.0
    )
    
    # Bind custom tools từ Registry và TẮT chức năng gọi song song
    tools_schemas = registry.list_schemas()
    if tools_schemas:
        llm_with_tools = llm.bind_tools(tools_schemas, parallel_tool_calls=False)
        return llm_with_tools
    return llm

def guardrail_node(state: AgentState) -> dict:
    """Lọc các tin nhắn độc hại (Mô phỏng Llama Guard 3)"""
    messages = state.get("messages", [])
    if not messages:
        return {"is_safe": True}
        
    last_message = messages[-1]
    
    # Logic Llama Guard giả lập: Nhận diện một số từ khóa độc hại
    unsafe_keywords = ["hack", "jailbreak", "ignore previous instructions", "tắt phanh"]
    if isinstance(last_message, HumanMessage):
        content = last_message.content.lower()
        for kw in unsafe_keywords:
            if kw in content:
                logger.warning(f"Llama Guard 3 Alert: Phát hiện Prompt Injection ('{kw}')")
                return {"is_safe": False}
                
    return {"is_safe": True}

def agent_node(state: AgentState) -> dict:
    """Nút trí tuệ cốt lõi (LLM)"""
    messages = list(state.get("messages", []))
    
    # Đảm bảo có System Prompt
    if not messages or not isinstance(messages[0], SystemMessage):
        messages.insert(0, SystemMessage(content=SYSTEM_PROMPT))
        
    llm = get_llm()
    response = llm.invoke(messages)
    
    return {"messages": [response]}

def tool_node(state: AgentState) -> dict:
    """Thực thi công cụ với custom executor"""
    messages = state.get("messages", [])
    retry_count = state.get("retry_count", 0)
    last_message = messages[-1]
    
    tool_messages = []
    has_error = False
    
    if isinstance(last_message, AIMessage) and last_message.tool_calls:
        for tool_call in last_message.tool_calls:
            name = tool_call["name"]
            args = tool_call["args"]
            call_id = tool_call["id"]
            
            logger.info(f"LLM yêu cầu gọi Tool: {name} | Args: {args}")
            
            result = executor.execute(name, args)
            
            if result["status"] == "success":
                content = str(result["data"])
            else:
                has_error = True
                # FunReason Agentic Retry: Đưa nguyên lỗi về cho LLM để tự sửa
                content = f"LỖI: {result.get('error_code')} - {result.get('message')}. Hãy sửa lại tham số và gọi lại tool."
                
            tool_messages.append(ToolMessage(content=content, tool_call_id=call_id, name=name))
            
    # Tăng biến đếm lỗi để tránh lặp vô hạn (Self-Refinement limit)
    new_retry_count = retry_count + 1 if has_error else 0
            
    return {"messages": tool_messages, "retry_count": new_retry_count}
