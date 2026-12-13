"""LangGraph Supervisor architecture for ScamShield AI (Final Capstone).

A central Supervisor Agent receives every user query, classifies the intent,
and routes work to specialized sub-agents. Each sub-agent owns a distinct
role and a distinct set of tools, and returns control to the Supervisor,
which decides the next step or finishes the turn.

    User query
        |
        v
    Supervisor Agent ---- intent: help / explain / history / safety ----+
        |                                                                |
        | intent: check_message                                          v
        v                                                  Conversation Agent
    Message Intelligence Agent   (tools: intake, entity extraction,
        |                          URL risk analysis)
        v
    Supervisor Agent
        |
        v
    Fraud Detection Agent        (tools: 26-rule evidence engine,
        |                          Groq LLM analysis, critic comparison,
        |                          risk scoring)
        v
    Supervisor Agent
        |
        v
    Safety & Report Agent        (tools: safety advisor, report writer,
        |                          SQLite history writer)
        v
    Supervisor Agent -> final answer

The nine original ScamShield worker agents (graph.py) are reused unchanged
inside the three sub-agents, so no detection behaviour is lost. Conversation
memory is provided by a LangGraph checkpointer keyed by ``thread_id``: the
same thread remembers the last checked message, its verdict and the chat
history, so follow-up questions such as "why is it a scam?" work.
"""

from __future__ import annotations

import os
import re
import uuid
from typing import TypedDict

from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, START, StateGraph

from graph import (
    ScamState,
    advisor_agent,
    critic_agent,
    entity_analyzer_agent,
    intake_agent,
    llm_agent,
    report_agent,
    route_after_rules,
    rules_agent,
    scoring_agent,
    url_risk_agent,
)


class SupervisorState(ScamState, total=False):
    """Shared state for the supervisor graph.

    Inherits every ScamState field (the analysis result) and adds the
    supervisor/conversation fields used for routing and memory.
    """

    user_query: str
    intent: str
    stage: str
    next_agent: str
    active_subagent: str
    supervisor_trace: list[dict]
    tools_used: list[str]
    conversation_history: list[dict]
    assistant_reply: str
    last_message: str
    last_verdict: str
    last_score: int
    error: dict


# --------------------------------------------------------------------------
# Tool registry: each sub-agent is bound to its own tools.
# --------------------------------------------------------------------------

SUB_AGENTS: dict[str, dict] = {
    "message_intelligence": {
        "name": "Message Intelligence Agent",
        "role": "Cleans the message, detects language, extracts links, "
        "numbers, brands and sensitive asks, and scores URL risk.",
        "tools": ["intake_tool", "entity_extraction_tool", "url_risk_tool"],
        "workers": ["Intake Agent", "Entity Analyzer Agent", "URL Risk Agent"],
    },
    "fraud_detection": {
        "name": "Fraud Detection Agent",
        "role": "Runs the 26-rule evidence engine and, when a Groq key is "
        "configured, the LLM analysis; the critic compares both engines "
        "and the scoring tool produces the final verdict.",
        "tools": ["rules_engine_tool", "llm_analysis_tool", "critic_tool", "risk_scoring_tool"],
        "workers": ["Rules Agent", "LLM Analysis Agent", "Critic Agent", "Risk Scoring Agent"],
    },
    "safety_report": {
        "name": "Safety & Report Agent",
        "role": "Writes practical safety steps and the final Roman Urdu "
        "report, and records the check in the SQLite history tool.",
        "tools": ["safety_advisor_tool", "report_writer_tool", "history_writer_tool"],
        "workers": ["Safety Advisor Agent", "Report Agent"],
    },
    "conversation": {
        "name": "Conversation Agent",
        "role": "Answers follow-up questions from conversation memory: "
        "explanations, safety advice, history summaries and help.",
        "tools": ["memory_tool", "history_reader_tool"],
        "workers": [],
    },
}

SUPERVISOR_INFO = {
    "name": "Supervisor Agent",
    "role": "Classifies every query, routes it to the right sub-agent, "
    "tracks progress in shared state and decides when the turn is complete.",
    "tools": ["intent_router_tool"],
}


def _supervisor_trace(state: SupervisorState, decision: str, detail: str) -> dict:
    return {
        "supervisor_trace": [
            *state.get("supervisor_trace", []),
            {"agent": "Supervisor Agent", "decision": decision, "detail": detail},
        ]
    }


def _tools(state: SupervisorState, names: list[str]) -> dict:
    used = list(state.get("tools_used", []))
    for name in names:
        if name not in used:
            used.append(name)
    return {"tools_used": used}


# --------------------------------------------------------------------------
# Supervisor
# --------------------------------------------------------------------------

_EXPLAIN_RE = re.compile(r"\b(why|kyun|kiun|wajah|explain|samjhao|reason)\b", re.I)
_HISTORY_RE = re.compile(r"\b(history|pichla|previous|last check|purane checks)\b", re.I)
_SAFETY_RE = re.compile(r"\b(what should i do|kya karun|kya karna|ab kya|next step|safety)\b", re.I)
_HELP_RE = re.compile(r"^\s*(hi|hello|salam|assalamualaikum|help|madad)\b", re.I)

_ANALYSIS_RESET: dict = {
    "normalized_message": "", "language": "", "links": [], "domains": [],
    "phone_numbers": [], "amounts": [], "brands": [], "sensitive_asks": [],
    "url_risk_score": 0, "url_findings": [], "rules_score": 0,
    "rules_reasons": [], "rules_tactics": [], "evidence": [],
    "llm_score": 0, "llm_confidence": 0, "llm_reasons": [], "llm_tactics": [],
    "llm_safety_steps": [], "llm_available": False, "llm_error": "",
    "disagreement": 0, "needs_human_review": False, "critic_note": "",
    "final_score": 0, "score": 0, "confidence": 0, "risk_level": "",
    "scam_type": "", "verdict": "", "tactics": [], "reasons": [],
    "safety_steps": [], "explanation": "", "method": "",
    "agent_trace": [], "trace_details": [], "tools_used": [],
    "supervisor_trace": [], "error": {},
}


def classify_intent(query: str, state: SupervisorState) -> str:
    """Intent router tool used by the Supervisor."""
    text = query.strip()
    has_memory = bool(state.get("last_message"))
    # Short follow-up questions use memory instead of a fresh analysis.
    if has_memory and len(text) <= 90:
        if _EXPLAIN_RE.search(text):
            return "explain_last"
        if _SAFETY_RE.search(text):
            return "safety_advice"
        if _HISTORY_RE.search(text):
            return "history"
    if _HISTORY_RE.search(text) and len(text) <= 60:
        return "history"
    if _HELP_RE.search(text) and len(text) <= 40:
        return "help"
    return "check_message"


def supervisor_agent(state: SupervisorState) -> SupervisorState:
    stage = state.get("stage", "start")

    if stage == "start":
        query = (state.get("user_query") or state.get("message") or "").strip()
        if not query:
            return {
                "intent": "error",
                "next_agent": "end",
                "error": {"code": "empty_query", "message": "Message empty hai"},
                "assistant_reply": "Pehle koi suspicious message paste karein, phir main check karunga.",
                **_supervisor_trace(state, "reject", "Empty query, koi sub-agent nahi chalaya"),
            }
        intent = classify_intent(query, state)
        history = [
            *state.get("conversation_history", []),
            {"role": "user", "content": query},
        ]
        if intent == "check_message":
            return {
                **_ANALYSIS_RESET,
                "message": query,
                "user_query": query,
                "intent": intent,
                "stage": "intelligence_done",
                "next_agent": "message_intelligence",
                "active_subagent": SUB_AGENTS["message_intelligence"]["name"],
                "conversation_history": history,
                **_tools({**state, "tools_used": []}, ["intent_router_tool"]),
                **_supervisor_trace(
                    {**state, "supervisor_trace": []},
                    "route",
                    "Intent check_message hai, Message Intelligence Agent ko bheja",
                ),
            }
        return {
            "user_query": query,
            "intent": intent,
            "stage": "conversation_done",
            "next_agent": "conversation",
            "active_subagent": SUB_AGENTS["conversation"]["name"],
            "conversation_history": history,
            "supervisor_trace": [],
            "tools_used": ["intent_router_tool"],
            **_supervisor_trace(
                {**state, "supervisor_trace": []},
                "route",
                f"Intent {intent} hai, Conversation Agent ko memory ke sath bheja",
            ),
        }

    if stage == "intelligence_done":
        return {
            "stage": "detection_done",
            "next_agent": "fraud_detection",
            "active_subagent": SUB_AGENTS["fraud_detection"]["name"],
            **_supervisor_trace(state, "route", "Entities tayyar hain, Fraud Detection Agent ko bheja"),
        }

    if stage == "detection_done":
        return {
            "stage": "report_done",
            "next_agent": "safety_report",
            "active_subagent": SUB_AGENTS["safety_report"]["name"],
            **_supervisor_trace(state, "route", "Verdict tayyar hai, Safety & Report Agent ko bheja"),
        }

    # report_done / conversation_done: close the turn and update memory.
    reply = state.get("assistant_reply") or state.get("explanation", "")
    update: dict = {
        "stage": "start",
        "next_agent": "end",
        "assistant_reply": reply,
        "conversation_history": [
            *state.get("conversation_history", []),
            {"role": "assistant", "content": reply},
        ],
        **_supervisor_trace(state, "finish", "Turn complete, jawab user ko bheja aur memory update ki"),
    }
    if state.get("intent") == "check_message" and state.get("verdict"):
        update["last_message"] = state.get("message", "")
        update["last_verdict"] = state.get("verdict", "")
        update["last_score"] = int(state.get("score", 0))
    return update


def route_from_supervisor(state: SupervisorState) -> str:
    return state.get("next_agent", "end")


# --------------------------------------------------------------------------
# Sub-agents (each wraps its worker agents + bound tools)
# --------------------------------------------------------------------------

def message_intelligence_agent(state: SupervisorState) -> SupervisorState:
    update: dict = {}
    current = dict(state)
    for worker in (intake_agent, entity_analyzer_agent, url_risk_agent):
        result = worker(current)  # type: ignore[arg-type]
        update.update(result)
        current.update(result)
    update.update(_tools(state, SUB_AGENTS["message_intelligence"]["tools"]))
    return update


def fraud_detection_agent(state: SupervisorState) -> SupervisorState:
    update: dict = {}
    current = dict(state)
    result = rules_agent(current)  # type: ignore[arg-type]
    update.update(result)
    current.update(result)
    # Conditional tool binding: LLM tool only when a Groq key is configured.
    if route_after_rules(current) == "llm":  # type: ignore[arg-type]
        result = llm_agent(current)  # type: ignore[arg-type]
        update.update(result)
        current.update(result)
    for worker in (critic_agent, scoring_agent):
        result = worker(current)  # type: ignore[arg-type]
        update.update(result)
        current.update(result)
    tools = ["rules_engine_tool", "critic_tool", "risk_scoring_tool"]
    if current.get("llm_available") or current.get("llm_error"):
        tools.insert(1, "llm_analysis_tool")
    update.update(_tools(state, tools))
    return update


def safety_report_agent(state: SupervisorState) -> SupervisorState:
    update: dict = {}
    current = dict(state)
    for worker in (advisor_agent, report_agent):
        result = worker(current)  # type: ignore[arg-type]
        update.update(result)
        current.update(result)
    update["assistant_reply"] = current.get("explanation", "")
    update.update(_tools(state, ["safety_advisor_tool", "report_writer_tool"]))
    return update


def conversation_agent(state: SupervisorState) -> SupervisorState:
    intent = state.get("intent", "help")
    tools = ["memory_tool"]
    if intent == "explain_last" and state.get("last_message"):
        reasons = state.get("reasons") or ["Koi mashhoor red flag nahi mila"]
        reply = (
            f"Pichla message {state.get('last_verdict', '')} tha, risk score "
            f"{state.get('last_score', 0)}/100. Wajah: " + "; ".join(reasons[:4]) + "."
        )
    elif intent == "safety_advice" and state.get("last_message"):
        steps = state.get("safety_steps") or ["OTP ya PIN kabhi share na karein"]
        reply = "Ab ye karein: " + " ".join(f"{i}. {s}" for i, s in enumerate(steps, 1))
    elif intent == "history":
        tools.append("history_reader_tool")
        try:
            from storage import history_stats

            stats = history_stats()
            reply = (
                f"History mein total {stats['total']} checks hain: {stats['scam']} scam, "
                f"{stats['suspicious']} suspicious, {stats['safe']} likely safe. "
                f"Average risk score {stats['average_score']}/100 hai."
            )
        except Exception as exc:  # structured error, never crash the chat
            reply = "History abhi parhi nahi ja saki, lekin naya message check kar sakta hun."
            return {
                "assistant_reply": reply,
                "error": {"code": "history_unavailable", "message": type(exc).__name__},
                **_tools(state, tools),
            }
    else:
        reply = (
            "Assalamualaikum, main ScamShield AI hun. Koi suspicious SMS ya WhatsApp "
            "message paste karein, Supervisor Agent usay Message Intelligence, Fraud "
            "Detection aur Safety & Report sub-agents se check karwayega."
        )
    return {"assistant_reply": reply, **_tools(state, tools)}


# --------------------------------------------------------------------------
# Graph with checkpointer memory
# --------------------------------------------------------------------------

def build_supervisor_graph(checkpointer=None):
    graph = StateGraph(SupervisorState)
    graph.add_node("supervisor", supervisor_agent)
    graph.add_node("message_intelligence", message_intelligence_agent)
    graph.add_node("fraud_detection", fraud_detection_agent)
    graph.add_node("safety_report", safety_report_agent)
    graph.add_node("conversation", conversation_agent)

    graph.add_edge(START, "supervisor")
    graph.add_conditional_edges(
        "supervisor",
        route_from_supervisor,
        {
            "message_intelligence": "message_intelligence",
            "fraud_detection": "fraud_detection",
            "safety_report": "safety_report",
            "conversation": "conversation",
            "end": END,
        },
    )
    for node in ("message_intelligence", "fraud_detection", "safety_report", "conversation"):
        graph.add_edge(node, "supervisor")
    return graph.compile(checkpointer=checkpointer or MemorySaver())


SUPERVISOR_GRAPH = build_supervisor_graph()


def run_supervisor(query: str, thread_id: str | None = None) -> dict:
    """Run one chat turn. Same thread_id keeps conversation memory."""
    if query is None or not str(query).strip():
        raise ValueError("Message empty hai")
    thread = thread_id or uuid.uuid4().hex
    config = {"configurable": {"thread_id": thread}}
    try:
        result = SUPERVISOR_GRAPH.invoke(
            {"user_query": str(query), "stage": "start"}, config=config
        )
    except Exception as exc:
        return {
            "thread_id": thread,
            "intent": "error",
            "assistant_reply": "Analysis ke doran masla aya, dobara try karein.",
            "error": {"code": "analysis_failed", "message": type(exc).__name__},
            "supervisor_trace": [],
            "tools_used": [],
        }
    result["thread_id"] = thread
    return result


def agent_directory() -> dict:
    """Supervisor + sub-agent directory for the API and UI."""
    return {
        "supervisor": SUPERVISOR_INFO,
        "sub_agents": [
            {"id": key, **value} for key, value in SUB_AGENTS.items()
        ],
        "llm_configured": bool(os.getenv("GROQ_API_KEY")),
    }
