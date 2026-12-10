"""LangGraph multi-agent workflow for Scam Message Checker.

Flow:
intake -> analyzer -> rules -> (llm if key exists) -> scoring -> advisor -> report
"""
import os
import re
from typing import TypedDict

from langgraph.graph import END, START, StateGraph

from checker import llm_check, rules_check


class ScamState(TypedDict, total=False):
    message: str
    language: str
    links: list[str]
    phone_numbers: list[str]
    sensitive_asks: list[str]
    rules_score: int
    rules_reasons: list[str]
    llm_score: int
    llm_reasons: list[str]
    llm_available: bool
    llm_error: str
    final_score: int
    score: int
    scam_type: str
    verdict: str
    reasons: list[str]
    safety_steps: list[str]
    method: str
    agent_trace: list[str]


def _trace(state: ScamState, name: str) -> list[str]:
    return [*state.get("agent_trace", []), name]


def intake_agent(state: ScamState) -> ScamState:
    message = " ".join(state["message"].strip().split())
    if re.search(r"[\u0600-\u06FF]", message):
        language = "Urdu"
    elif re.search(r"\b(aap|hai|nahi|karen|bhej|mubarak|inaam)\b", message.lower()):
        language = "Roman Urdu"
    else:
        language = "English"
    return {"message": message, "language": language, "agent_trace": _trace(state, "Intake Agent")}


def analyzer_agent(state: ScamState) -> ScamState:
    message = state["message"]
    links = re.findall(r"(?:https?://|www\.|bit\.ly/|tinyurl\.com/|t\.me/)\S+", message, flags=re.I)
    phone_numbers = re.findall(r"(?:\+92|0)3\d{2}[-\s]?\d{7}", message)
    sensitive_asks = []
    checks = {
        "OTP": r"\botp\b|verification code",
        "PIN": r"pin code|\bpin\b",
        "Password": r"password",
        "CNIC": r"cnic|shanakhti card",
        "Bank details": r"account number|iban|card number",
    }
    for label, pattern in checks.items():
        if re.search(pattern, message, flags=re.I):
            sensitive_asks.append(label)
    return {
        "links": links,
        "phone_numbers": phone_numbers,
        "sensitive_asks": sensitive_asks,
        "agent_trace": _trace(state, "Link and Phone Analyzer"),
    }


def rules_agent(state: ScamState) -> ScamState:
    result = rules_check(state["message"])
    return {
        "rules_score": int(result["score"]),
        "rules_reasons": list(result["reasons"]),
        "agent_trace": _trace(state, "Rules Agent"),
    }


def route_after_rules(state: ScamState) -> str:
    try:
        from dotenv import load_dotenv

        load_dotenv()
    except Exception:
        pass
    return "llm" if os.getenv("GROQ_API_KEY") else "scoring"


def llm_agent(state: ScamState) -> ScamState:
    try:
        result = llm_check(state["message"])
        return {
            "llm_available": True,
            "llm_score": int(result.get("score", 0)),
            "llm_reasons": list(result.get("reasons", [])),
            "scam_type": str(result.get("scam_type", "")),
            "agent_trace": _trace(state, "LLM Analysis Agent"),
        }
    except Exception as exc:
        return {
            "llm_available": False,
            "llm_error": type(exc).__name__,
            "agent_trace": _trace(state, "LLM Analysis Agent (fallback)"),
        }


def _infer_scam_type(state: ScamState) -> str:
    if state.get("scam_type"):
        return state["scam_type"]
    text = state["message"].lower()
    patterns = [
        ("OTP / bank impersonation fraud", r"otp|pin|bank|account (band|block)"),
        ("Prize / lucky draw scam", r"mubarak|inaam|lottery|prize|jeet"),
        ("Parcel / customs scam", r"parcel|customs|courier|delivery"),
        ("Fake job scam", r"job|ghar bethay|part time|registration fee"),
        ("Investment scam", r"invest|munafa|profit|double"),
        ("Mobile account fraud", r"jazzcash|easypaisa|raast"),
        ("Phishing link scam", r"bit\.ly|tinyurl|click|link"),
    ]
    for label, pattern in patterns:
        if re.search(pattern, text):
            return label
    return "No clear scam type"


def scoring_agent(state: ScamState) -> ScamState:
    rules_score = int(state.get("rules_score", 0))
    if state.get("llm_available"):
        llm_score = int(state.get("llm_score", 0))
        final_score = round((0.6 * llm_score) + (0.4 * rules_score))
        if rules_score >= 70:
            final_score = max(final_score, 70)
    else:
        final_score = rules_score
    final_score = max(0, min(100, final_score))

    if final_score >= 40:
        verdict = "SCAM"
    elif final_score >= 15:
        verdict = "SUSPICIOUS (shak hai)"
    else:
        verdict = "LIKELY SAFE"

    reasons = []
    for reason in [*state.get("rules_reasons", []), *state.get("llm_reasons", [])]:
        if reason and reason not in reasons:
            reasons.append(reason)
    if state.get("links"):
        reasons.append("Message mein link diya gaya hai, usay kholne se pehle verify karein")
    if state.get("sensitive_asks"):
        asks = ", ".join(state["sensitive_asks"])
        reasons.append(f"Sensitive malomat mangi gayi hai: {asks}")

    return {
        "final_score": final_score,
        "score": final_score,
        "verdict": verdict,
        "scam_type": _infer_scam_type(state),
        "reasons": reasons or ["Koi mashhoor red flag nahi mila"],
        "agent_trace": _trace(state, "Risk Scoring Agent"),
    }


def advisor_agent(state: ScamState) -> ScamState:
    steps = []
    if state.get("sensitive_asks"):
        steps.append("OTP, PIN, password ya CNIC kisi ke sath share na karein")
    if state.get("links"):
        steps.append("Message wala link mat kholein")
    if state["verdict"] == "SCAM":
        steps.extend([
            "Sender ko reply ya call back na karein",
            "Bank ya company ki official helpline se khud verify karein",
            "Message ko report karke block kar dein",
        ])
    elif "SUSPICIOUS" in state["verdict"]:
        steps.extend([
            "Paisay ya malomat bhejne se pehle official number par verify karein",
            "Jaldi karne ke pressure mein faisla na karein",
        ])
    else:
        steps.append("Phir bhi sender aur link ko ek dafa verify kar lein")
    return {"safety_steps": steps, "agent_trace": _trace(state, "Safety Advisor Agent")}


def report_agent(state: ScamState) -> ScamState:
    method = "langgraph-llm" if state.get("llm_available") else "langgraph-rules"
    return {"method": method, "agent_trace": _trace(state, "Report Agent")}


def build_graph():
    graph = StateGraph(ScamState)
    graph.add_node("intake", intake_agent)
    graph.add_node("analyzer", analyzer_agent)
    graph.add_node("rules", rules_agent)
    graph.add_node("llm", llm_agent)
    graph.add_node("scoring", scoring_agent)
    graph.add_node("advisor", advisor_agent)
    graph.add_node("report", report_agent)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "analyzer")
    graph.add_edge("analyzer", "rules")
    graph.add_conditional_edges("rules", route_after_rules, {"llm": "llm", "scoring": "scoring"})
    graph.add_edge("llm", "scoring")
    graph.add_edge("scoring", "advisor")
    graph.add_edge("advisor", "report")
    graph.add_edge("report", END)
    return graph.compile()


APP_GRAPH = build_graph()


def check_message_with_graph(message: str) -> dict:
    return APP_GRAPH.invoke({"message": message, "agent_trace": []})
