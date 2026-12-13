"""FastAPI backend for ScamShield AI (Final Capstone).

The LangGraph Supervisor workflow is exposed through clean REST endpoints
with Pydantic request/response validation and structured errors.

Run:
    uvicorn api:app --reload --port 8000

Then open http://127.0.0.1:8000/docs

Endpoints:
    GET  /health        service status
    GET  /agents        supervisor + sub-agent directory with tool bindings
    POST /check         analyse one suspicious message (supervisor routing)
    POST /chat          conversational turn with thread_id memory
    POST /check/batch   analyse up to 100 messages
    GET  /history       SQLite check history + stats
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field

from storage import history_stats, list_checks, save_check
from supervisor import agent_directory, run_supervisor

app = FastAPI(
    title="ScamShield AI API",
    description=(
        "LangGraph Supervisor multi-agent fraud message analysis for Pakistan. "
        "A Supervisor Agent routes each query to Message Intelligence, Fraud "
        "Detection, Safety & Report or Conversation sub-agents."
    ),
    version="3.0.0",
)


# --------------------------------------------------------------------------
# Pydantic schemas
# --------------------------------------------------------------------------

class CheckRequest(BaseModel):
    message: str = Field(..., min_length=3, max_length=5000, examples=[
        "Main HBL security team se bol raha hun, OTP bhejein warna account band ho jayega"
    ])
    thread_id: str | None = Field(default=None, max_length=128)
    save_to_history: bool = True


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=5000)
    thread_id: str | None = Field(default=None, max_length=128)


class BatchRequest(BaseModel):
    messages: list[str] = Field(..., min_length=1, max_length=100)
    save_to_history: bool = False


class SupervisorStep(BaseModel):
    agent: str
    decision: str
    detail: str


class CheckResponse(BaseModel):
    thread_id: str
    intent: str
    verdict: str | None = None
    score: int | None = None
    confidence: int | None = None
    risk_level: str | None = None
    scam_type: str | None = None
    language: str | None = None
    tactics: list[str] = []
    reasons: list[str] = []
    safety_steps: list[str] = []
    explanation: str = ""
    assistant_reply: str = ""
    links: list[str] = []
    domains: list[str] = []
    phone_numbers: list[str] = []
    amounts: list[str] = []
    brands: list[str] = []
    sensitive_asks: list[str] = []
    evidence: list[dict] = []
    url_findings: list[str] = []
    rules_score: int | None = None
    llm_score: int | None = None
    llm_available: bool = False
    needs_human_review: bool = False
    critic_note: str = ""
    method: str = ""
    active_subagent: str = ""
    supervisor_trace: list[SupervisorStep] = []
    tools_used: list[str] = []
    agent_trace: list[str] = []
    trace_details: list[dict] = []
    history_id: int | None = None
    error: dict = {}


class ChatResponse(BaseModel):
    thread_id: str
    intent: str
    assistant_reply: str
    active_subagent: str = ""
    supervisor_trace: list[SupervisorStep] = []
    tools_used: list[str] = []
    verdict: str | None = None
    score: int | None = None
    conversation_turns: int = 0
    error: dict = {}


# --------------------------------------------------------------------------
# Structured error handling
# --------------------------------------------------------------------------

@app.exception_handler(RequestValidationError)
async def validation_error_handler(request: Request, exc: RequestValidationError):
    return JSONResponse(
        status_code=422,
        content={"error": {"code": "validation_error", "message": str(exc.errors()[0]["msg"])}},
    )


@app.exception_handler(HTTPException)
async def http_error_handler(request: Request, exc: HTTPException):
    return JSONResponse(
        status_code=exc.status_code,
        content={"error": {"code": "http_error", "message": str(exc.detail)}},
    )


@app.exception_handler(Exception)
async def unhandled_error_handler(request: Request, exc: Exception):
    return JSONResponse(
        status_code=500,
        content={"error": {"code": "internal_error", "message": type(exc).__name__}},
    )


# --------------------------------------------------------------------------
# Helpers
# --------------------------------------------------------------------------

def _check_payload(result: dict, history_id: int | None = None) -> dict:
    keys = [
        "thread_id", "intent", "verdict", "score", "confidence", "risk_level",
        "scam_type", "language", "tactics", "reasons", "safety_steps",
        "explanation", "assistant_reply", "links", "domains", "phone_numbers",
        "amounts", "brands", "sensitive_asks", "evidence", "url_findings",
        "rules_score", "llm_score", "llm_available", "needs_human_review",
        "critic_note", "method", "active_subagent", "supervisor_trace",
        "tools_used", "agent_trace", "trace_details", "error",
    ]
    payload = {key: result.get(key) for key in keys}
    payload["history_id"] = history_id
    return payload


def _run_check(message: str, thread_id: str | None, save: bool) -> dict:
    result = run_supervisor(message, thread_id=thread_id)
    history_id = None
    if save and result.get("intent") == "check_message" and result.get("verdict"):
        try:
            history_id = save_check(message, result)
        except Exception:
            history_id = None  # history is best-effort, analysis still returns
    return _check_payload(result, history_id)


# --------------------------------------------------------------------------
# Endpoints
# --------------------------------------------------------------------------

@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ScamShield AI", "version": "3.0.0"}


@app.get("/agents")
def agents() -> dict:
    return agent_directory()


@app.post("/check", response_model=CheckResponse)
def check(request: CheckRequest) -> dict:
    if not request.message.strip():
        raise HTTPException(status_code=422, detail="Message empty hai")
    return _run_check(request.message, request.thread_id, request.save_to_history)


@app.post("/chat", response_model=ChatResponse)
def chat(request: ChatRequest) -> dict:
    if not request.message.strip():
        raise HTTPException(status_code=422, detail="Message empty hai")
    result = run_supervisor(request.message, thread_id=request.thread_id)
    if result.get("intent") == "check_message" and result.get("verdict"):
        try:
            save_check(request.message, result)
        except Exception:
            pass
    return {
        "thread_id": result.get("thread_id", ""),
        "intent": result.get("intent", ""),
        "assistant_reply": result.get("assistant_reply", ""),
        "active_subagent": result.get("active_subagent", ""),
        "supervisor_trace": result.get("supervisor_trace", []),
        "tools_used": result.get("tools_used", []),
        "verdict": result.get("verdict"),
        "score": result.get("score"),
        "conversation_turns": len(result.get("conversation_history", [])),
        "error": result.get("error", {}),
    }


@app.post("/check/batch")
def check_batch(request: BatchRequest) -> dict:
    results = []
    for message in request.messages:
        if not message.strip():
            continue
        payload = _run_check(message, None, request.save_to_history)
        results.append({"message_preview": message[:120], **payload})
    return {"count": len(results), "results": results}


@app.get("/history")
def history(limit: int = 50) -> dict:
    return {"stats": history_stats(), "checks": list_checks(limit=min(limit, 500))}
