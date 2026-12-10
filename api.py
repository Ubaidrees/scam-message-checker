"""FastAPI backend for ScamShield AI.

Run:
    uvicorn api:app --reload

Then open http://127.0.0.1:8000/docs
"""

from __future__ import annotations

from fastapi import FastAPI, HTTPException
from pydantic import BaseModel, Field

from graph import check_message_with_graph
from storage import history_stats, list_checks, save_check

app = FastAPI(
    title="ScamShield AI API",
    description="LangGraph multi-agent fraud message analysis for Pakistan",
    version="2.0.0",
)


class CheckRequest(BaseModel):
    message: str = Field(..., min_length=3, max_length=5000)
    save_to_history: bool = True


class BatchRequest(BaseModel):
    messages: list[str] = Field(..., min_length=1, max_length=100)
    save_to_history: bool = False


def public_result(result: dict) -> dict:
    keys = [
        "verdict", "score", "confidence", "risk_level", "scam_type",
        "language", "tactics", "reasons", "safety_steps", "explanation",
        "links", "domains", "phone_numbers", "amounts", "brands",
        "sensitive_asks", "evidence", "url_findings", "rules_score",
        "llm_score", "llm_available", "needs_human_review", "critic_note",
        "method", "agent_trace", "trace_details",
    ]
    return {key: result.get(key) for key in keys}


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "service": "ScamShield AI", "version": "2.0.0"}


@app.post("/check")
def check(request: CheckRequest) -> dict:
    try:
        result = check_message_with_graph(request.message)
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    if request.save_to_history:
        result["history_id"] = save_check(request.message, result)
    return public_result(result) | {"history_id": result.get("history_id")}


@app.post("/check/batch")
def check_batch(request: BatchRequest) -> dict:
    results = []
    for message in request.messages:
        if not message.strip():
            continue
        result = check_message_with_graph(message)
        if request.save_to_history:
            save_check(message, result)
        results.append({"message_preview": message[:120], **public_result(result)})
    return {"count": len(results), "results": results}


@app.get("/history")
def history(limit: int = 50) -> dict:
    return {"stats": history_stats(), "checks": list_checks(limit=min(limit, 500))}
