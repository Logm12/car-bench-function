import os
import sys
import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

# Ensure src is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from src.agent.session_store import build_session_store
from src.agent_connector import AgentConnector

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("API")

app = FastAPI(title="Car Agent API")

# Configure CORS so the Next.js frontend can connect
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # For development; restrict in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Initialize the agent connector
agent_connector = AgentConnector()
session_store = build_session_store()

class ChatRequest(BaseModel):
    message: str
    session_id: Optional[str] = None
    thread_id: Optional[str] = None
    driver_id: str = "default-driver"

class ResumeRequest(BaseModel):
    thread_id: str
    approved: bool
    session_id: Optional[str] = None

class SessionCreateRequest(BaseModel):
    driver_id: str = "default-driver"
    title: Optional[str] = None

class SessionRenameRequest(BaseModel):
    title: str

class SessionSummary(BaseModel):
    id: str
    thread_id: str
    driver_id: str
    title: str
    status: str
    created_at: str
    updated_at: str

class SessionDetail(SessionSummary):
    messages: List[Dict[str, Any]] = Field(default_factory=list)
    tool_events: List[Dict[str, Any]] = Field(default_factory=list)
    agent_snapshot: Optional[Dict[str, Any]] = None

class ChatResponse(BaseModel):
    status: str
    message: str
    session_id: Optional[str] = None
    thread_id: str
    decision: Optional[str] = None
    selected_tools: List[str] = Field(default_factory=list)
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    confirmation: Optional[Dict[str, Any]] = None
    memory_context: Optional[str] = None
    last_error: Optional[Dict[str, Any]] = None
    trace: Dict[str, Any] = Field(default_factory=dict)

def _model_dump(model) -> Dict[str, Any]:
    if hasattr(model, "model_dump"):
        return model.model_dump()
    return model.dict()

def _extract_tool_calls(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    messages = state.get("messages") or []
    for msg in reversed(messages):
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            return list(msg.tool_calls)
    return []

def _to_chat_response(response, session_id: Optional[str] = None) -> ChatResponse:
    state = response.state or {}
    selected_tools = state.get("selected_tools_trace") or state.get("selected_tools") or []
    last_error = None
    if state.get("last_error_code") or state.get("last_error_message"):
        last_error = {
            "code": state.get("last_error_code"),
            "message": state.get("last_error_message"),
        }

    trace = {
        "decision": state.get("decision"),
        "response_status": state.get("response_status") or response.status,
        "selected_tools": selected_tools,
        "missing_information": state.get("missing_information") or [],
        "pending_intent": state.get("pending_intent"),
        "retry_count": state.get("retry_count", 0),
    }

    return ChatResponse(
        status=response.status,
        message=response.message,
        session_id=session_id,
        thread_id=response.thread_id,
        decision=state.get("decision"),
        selected_tools=selected_tools,
        tool_calls=_extract_tool_calls(state),
        confirmation=response.confirmation,
        memory_context=state.get("memory_context"),
        last_error=last_error,
        trace=trace,
    )

def _ensure_session(session_id: Optional[str], driver_id: str, title: Optional[str], thread_id: Optional[str] = None) -> Dict[str, Any]:
    if session_id:
        session = session_store.get_session(session_id)
        if session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        return session
    return session_store.create_session(driver_id=driver_id, title=title, thread_id=thread_id)

def _persist_chat_turn(session_id: str, user_text: str, chat_response: ChatResponse) -> None:
    session_store.append_message(session_id, "user", user_text)
    session_store.append_message(session_id, "assistant", chat_response.message, chat_response.status)

    tool_status = "requires_confirmation" if chat_response.status == "confirmation_required" else "called"
    if chat_response.status in {"blocked", "unsupported"}:
        tool_status = chat_response.status

    for tool_call in chat_response.tool_calls:
        session_store.append_tool_event(
            session_id,
            tool_call.get("name", "(unknown)"),
            tool_status,
            tool_call.get("args") or {},
            tool_call,
        )

    if not chat_response.tool_calls and chat_response.selected_tools and chat_response.status not in {"blocked", "unsupported"}:
        selected_status = "clarification" if chat_response.status == "clarification_required" else "selected"
        known_args = (chat_response.trace.get("pending_intent") or {}).get("known_arguments") or {}
        for tool_name in chat_response.selected_tools:
            session_store.append_tool_event(session_id, tool_name, selected_status, known_args)

    session_store.save_snapshot(
        session_id=session_id,
        status=chat_response.status,
        decision=chat_response.decision,
        selected_tools=chat_response.selected_tools,
        trace=chat_response.trace,
        latest_response=_model_dump(chat_response),
        thread_id=chat_response.thread_id,
    )

@app.get("/api/sessions", response_model=List[SessionSummary])
async def list_sessions(driver_id: str = "default-driver"):
    return session_store.list_sessions(driver_id)

@app.post("/api/sessions", response_model=SessionDetail)
async def create_session(request: SessionCreateRequest):
    return session_store.create_session(driver_id=request.driver_id, title=request.title)

@app.get("/api/sessions/{session_id}", response_model=SessionDetail)
async def get_session(session_id: str):
    session = session_store.get_session(session_id)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@app.patch("/api/sessions/{session_id}", response_model=SessionDetail)
async def rename_session(session_id: str, request: SessionRenameRequest):
    session = session_store.rename_session(session_id, request.title)
    if session is None:
        raise HTTPException(status_code=404, detail="Session not found")
    return session

@app.delete("/api/sessions/{session_id}")
async def delete_session(session_id: str):
    if not session_store.delete_session(session_id):
        raise HTTPException(status_code=404, detail="Session not found")
    return {"status": "deleted"}

@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        session = _ensure_session(
            session_id=request.session_id,
            driver_id=request.driver_id,
            title=request.message,
            thread_id=request.thread_id,
        )
        response = agent_connector.invoke(
            user_text=request.message,
            driver_id=request.driver_id,
            thread_id=request.thread_id or session["thread_id"]
        )
        chat_response = _to_chat_response(response, session_id=session["id"])
        _persist_chat_turn(session["id"], request.message, chat_response)
        return chat_response
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error in chat endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/api/resume", response_model=ChatResponse)
async def resume_endpoint(request: ResumeRequest):
    try:
        session = session_store.get_session(request.session_id) if request.session_id else None
        if request.session_id and session is None:
            raise HTTPException(status_code=404, detail="Session not found")
        response = agent_connector.resume(
            approved=request.approved,
            thread_id=request.thread_id,
        )
        chat_response = _to_chat_response(response, session_id=request.session_id)
        if request.session_id:
            user_text = "Đồng ý thực thi." if request.approved else "Từ chối thực thi."
            _persist_chat_turn(request.session_id, user_text, chat_response)
        return chat_response
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error in resume endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("src.api:app", host="0.0.0.0", port=8000, reload=True)
