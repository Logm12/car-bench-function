import logging
import os
import sys
from typing import Any, Dict, List, Optional

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

# Ensure src is in the path
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))

from src.agent_connector import AgentConnector
from src.state.vehicle_state_store import vehicle_state_store
from src.tools.registry import registry
from src.agent.nodes import memory_service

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


class ChatRequest(BaseModel):
    message: str
    thread_id: Optional[str] = None
    driver_id: str = "default-driver"
    disabled_tools: List[str] = Field(default_factory=list)


class ResumeRequest(BaseModel):
    thread_id: str
    approved: bool


class ChatResponse(BaseModel):
    status: str
    message: str
    thread_id: str
    decision: Optional[str] = None
    selected_tools: List[str] = Field(default_factory=list)
    tool_calls: List[Dict[str, Any]] = Field(default_factory=list)
    tool_executions: List[Dict[str, Any]] = Field(default_factory=list)
    confirmation: Optional[Dict[str, Any]] = None
    memory_context: Optional[str] = None
    last_error: Optional[Dict[str, Any]] = None
    vehicle_state: Optional[Dict[str, Any]] = None
    trace: Dict[str, Any] = Field(default_factory=dict)


def _extract_tool_calls(state: Dict[str, Any]) -> List[Dict[str, Any]]:
    messages = state.get("messages") or []
    for msg in reversed(messages):
        if hasattr(msg, "tool_calls") and msg.tool_calls:
            return list(msg.tool_calls)
    return []


def _to_chat_response(response) -> ChatResponse:
    state = response.state or {}
    selected_tools = state.get("selected_tools_trace") or state.get("selected_tools") or []
    tool_executions = state.get("executed_tool_calls") or []
    last_error = None
    if state.get("last_error_code") or state.get("last_error_message"):
        last_error = {
            "code": state.get("last_error_code"),
            "message": state.get("last_error_message"),
        }

    trace = {
        "input_guard": state.get("input_guard") or {"decision": "safe", "category": None, "reason": "No input guard result recorded."},
        "decision": state.get("decision"),
        "decision_output": state.get("decision_output")
        or {
            "choice": state.get("decision"),
            "missing_information": state.get("missing_information") or [],
            "clarification_question": state.get("clarification_question"),
            "reason": "Decision output was reconstructed from graph state.",
        },
        "selector_output": state.get("selector_output")
        or {
            "status": state.get("selection_status") or ("SELECTED" if selected_tools else "NO_MATCH"),
            "selected_tools": selected_tools,
            "reason": "Selector output was reconstructed from graph state.",
        },
        "output_guard": state.get("output_guard") or {"decision": "safe", "category": None, "reason": "No output guard result recorded."},
        "response_status": state.get("response_status") or response.status,
        "selected_tools": selected_tools,
        "missing_information": state.get("missing_information") or [],
        "pending_intent": state.get("pending_intent"),
        "retry_count": state.get("retry_count", 0),
    }

    return ChatResponse(
        status=response.status,
        message=response.message,
        thread_id=response.thread_id,
        decision=state.get("decision"),
        selected_tools=selected_tools,
        tool_calls=tool_executions or _extract_tool_calls(state),
        tool_executions=tool_executions,
        confirmation=response.confirmation,
        memory_context=state.get("memory_context"),
        last_error=last_error,
        vehicle_state=state.get("vehicle_state") or vehicle_state_store.get_state(state.get("driver_id")),
        trace=trace,
    )


@app.post("/api/chat", response_model=ChatResponse)
async def chat_endpoint(request: ChatRequest):
    try:
        response = agent_connector.invoke(
            user_text=request.message,
            driver_id=request.driver_id,
            thread_id=request.thread_id,
            disabled_tools=request.disabled_tools,
        )
        return _to_chat_response(response)
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error in chat endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tools")
async def get_tools_endpoint():
    return {"tools": registry.list_tool_names(), "schemas": registry.list_schemas()}


@app.get("/api/vehicle-state")
async def get_vehicle_state_endpoint(state_id: Optional[str] = None):
    states = vehicle_state_store.list_states()
    if not states:
        raise HTTPException(status_code=404, detail="Vehicle state fixture not found")

    if state_id:
        state = vehicle_state_store.get_state(state_id)
        if state and state.get("state_id") == state_id:
            return {"state": state, "states": states}
        raise HTTPException(status_code=404, detail=f"Vehicle state '{state_id}' not found")

    return {"state": states[0], "states": states}


@app.get("/api/memory")
async def get_memory_endpoint(driver_id: str):
    if not driver_id:
        raise HTTPException(status_code=400, detail="driver_id is required")
    try:
        memories = memory_service.get_all(driver_id)
        return {"driver_id": driver_id, "memories": memories}
    except Exception as e:
        logger.error(f"Error in memory endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/debug_memory")
async def debug_memory_endpoint(driver_id: str):
    try:
        return {"raw": memory_service._client().get_all(filters={"user_id": driver_id})}
    except Exception as e:
        import traceback
        return {"error": str(e), "trace": traceback.format_exc()}

@app.post("/api/resume", response_model=ChatResponse)
async def resume_endpoint(request: ResumeRequest):
    try:
        response = agent_connector.resume(
            approved=request.approved,
            thread_id=request.thread_id,
        )
        return _to_chat_response(response)
    except Exception as e:
        if isinstance(e, HTTPException):
            raise e
        logger.error(f"Error in resume endpoint: {e}", exc_info=True)
        raise HTTPException(status_code=500, detail=str(e))


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("src.api:app", host="0.0.0.0", port=8000, reload=True)
