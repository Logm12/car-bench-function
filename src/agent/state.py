import operator
from typing import Annotated, Sequence, TypedDict
from langchain_core.messages import BaseMessage

class AgentState(TypedDict):
    # Lịch sử hội thoại nhiều lượt (Multi-turn conversational state)
    messages: Annotated[Sequence[BaseMessage], operator.add]
    
    # Cờ an toàn đánh giá bởi Llama Guard 3
    is_safe: bool
    
    # Số lần Agent tự sửa lỗi (FunReason Self-Refinement)
    retry_count: int
