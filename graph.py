"""LangGraph multi-agent workflow for ScamShield AI.

Graph:
Intake -> Entity Analyzer -> URL Risk -> Rules
       -> LLM Analysis (conditional, only when a Groq key exists)
       -> Critic -> Risk Scoring -> Safety Advisor -> Report

Every node reads and updates one shared ScamState. The critic compares the
independent rules and LLM engines. If they disagree strongly, the final
score stays conservative and the report asks for human verification instead
of pretending certainty.
"""

from __future__ import annotations

import os
import re
from typing import TypedDict
from urllib.parse import urlparse

from langgraph.graph import END, START, StateGraph

from checker import llm_check, rules_check, verdict_for_score


class ScamState(TypedDict, total=False):
    message: str
    normalized_message: str
    language: str
    links: list[str]
    domains: list[str]
    phone_numbers: list[str]
    amounts: list[str]
    brands: list[str]
    sensitive_asks: list[str]
    url_risk_score: int
    url_findings: list[str]
    rules_score: int
    rules_reasons: list[str]
    rules_tactics: list[str]
    evidence: list[dict]
    llm_score: int
    llm_confidence: int
    llm_reasons: list[str]
    llm_tactics: list[str]
    llm_safety_steps: list[str]
    llm_available: bool
    llm_error: str
    disagreement: int
    needs_human_review: bool
    critic_note: str
    final_score: int
    score: int
    confidence: int
    risk_level: str
    scam_type: str
    verdict: str
    tactics: list[str]
    reasons: list[str]
    safety_steps: list[str]
    explanation: str
    method: str
    agent_trace: list[str]
    trace_details: list[dict]


def _trace(state: ScamState, name: str, detail: str) -> dict:
    return {
        "agent_trace": [*state.get("agent_trace", []), name],
        "trace_details": [
            *state.get("trace_details", []),
            {"agent": name, "detail": detail},
        ],
    }


def intake_agent(state: ScamState) -> ScamState:
    raw = state.get("message", "")
    message = " ".join(raw.strip().split())
    if re.search(r"[\u0600-\u06FF]", message):
        language = "Urdu"
    elif re.search(
        r"\b(aap|hai|nahi|karen|karein|bhej|mubarak|inaam|paisay|malomat)\b",
        message.lower(),
    ):
        language = "Roman Urdu"
    else:
        language = "English"
    return {
        "message": message,
        "normalized_message": message.lower(),
        "language": language,
        **_trace(state, "Intake Agent", f"Message clean kiya, language {language} detect hui"),
    }


BRANDS = {
    "HBL": r"\bhbl\b", "Meezan Bank": r"meezan", "UBL": r"\bubl\b",
    "MCB": r"\bmcb\b", "Bank Alfalah": r"alfalah", "JazzCash": r"jazzcash",
    "Easypaisa": r"easypaisa", "Raast": r"raast", "WhatsApp": r"whatsapp",
    "PTA": r"\bpta\b", "FBR": r"\bfbr\b", "NADRA": r"nadra",
}

OFFICIAL_DOMAINS = {
    "hbl.com", "meezanbank.com", "ubldigital.com", "mcb.com.pk",
    "bankalfalah.com", "jazzcash.com.pk", "easypaisa.com.pk",
    "whatsapp.com", "pta.gov.pk", "fbr.gov.pk", "nadra.gov.pk",
}


def entity_analyzer_agent(state: ScamState) -> ScamState:
    message = state["message"]
    links = re.findall(
        r"(?:https?://|www\.)[^\s]+|(?:bit\.ly|tinyurl\.com|t\.me|rb\.gy|cutt\.ly)/[^\s]+",
        message, flags=re.I,
    )
    links = [link.rstrip(".,)") for link in links]
    domains = []
    for link in links:
        parsed = urlparse(link if "://" in link else f"https://{link}")
        if parsed.netloc:
            domains.append(parsed.netloc.lower().removeprefix("www."))
    phone_numbers = re.findall(r"(?:\+92|0)3\d{2}[-\s]?\d{7}", message)
    amounts = re.findall(r"(?:Rs\.?|PKR|rupay|rupees?)\s?[\d,]+|[\d,]+\s?(?:Rs\.?|PKR|rupay)", message, flags=re.I)
    brands = [name for name, pattern in BRANDS.items() if re.search(pattern, message, flags=re.I)]
    checks = {
        "OTP": r"\botp\b|verification code|tasdeeqi code",
        "PIN": r"pin code|\bpin\b",
        "Password": r"password",
        "CNIC": r"cnic|shanakhti card",
        "Bank details": r"account number|iban|card number",
        "Screen access": r"screen ?share|anydesk|teamviewer",
        "Recovery code": r"recovery code",
    }
    sensitive = [label for label, pattern in checks.items() if re.search(pattern, message, flags=re.I)]
    detail = f"{len(links)} link, {len(phone_numbers)} phone number, {len(brands)} brand aur {len(sensitive)} sensitive ask mile"
    return {
        "links": links, "domains": domains, "phone_numbers": phone_numbers,
        "amounts": amounts, "brands": brands, "sensitive_asks": sensitive,
        **_trace(state, "Entity Analyzer Agent", detail),
    }


def url_risk_agent(state: ScamState) -> ScamState:
    score = 0
    findings: list[str] = []
    shorteners = {"bit.ly", "tinyurl.com", "t.me", "rb.gy", "cutt.ly"}
    risky_tlds = {".xyz", ".top", ".click", ".buzz", ".work", ".live"}
    for domain in state.get("domains", []):
        if domain in shorteners:
            score += 18
            findings.append(f"Short link domain {domain} asal website chhupa raha hai")
        if re.fullmatch(r"\d{1,3}(?:\.\d{1,3}){3}", domain):
            score += 25
            findings.append("Link mein domain ki jagah IP address hai")
        if any(domain.endswith(tld) for tld in risky_tlds):
            score += 10
            findings.append(f"Domain {domain} ka extension mashkook hai")
        if "xn--" in domain:
            score += 18
            findings.append("Domain mein punycode hai, jo nakli naam chhupane ke liye istemal ho sakta hai")
        if state.get("brands") and domain not in OFFICIAL_DOMAINS and domain not in shorteners:
            score += 14
            findings.append(f"Brand ka naam hai lekin domain {domain} official list mein nahi hai")
        if domain.count("-") >= 2:
            score += 6
            findings.append(f"Domain {domain} mein ghair-mamooli hyphens hain")
    score = min(score, 35)
    detail = "; ".join(findings) if findings else "Koi risky link pattern nahi mila"
    return {
        "url_risk_score": score, "url_findings": findings,
        **_trace(state, "URL Risk Agent", detail),
    }


def rules_agent(state: ScamState) -> ScamState:
    result = rules_check(state["message"])
    return {
        "rules_score": int(result["score"]),
        "rules_reasons": list(result["reasons"]),
        "rules_tactics": list(result["tactics"]),
        "evidence": list(result["evidence"]),
        **_trace(state, "Rules Agent", f"{len(result['evidence'])} red flags mile, rules score {result['score']}/100"),
    }


def route_after_rules(state: ScamState) -> str:
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    return "llm" if os.getenv("GROQ_API_KEY") else "critic"


def llm_agent(state: ScamState) -> ScamState:
    try:
        result = llm_check(state["message"])
        return {
            "llm_available": True,
            "llm_score": int(result.get("score", 0)),
            "llm_confidence": int(result.get("confidence", 60)),
            "llm_reasons": list(result.get("reasons", [])),
            "llm_tactics": list(result.get("tactics", [])),
            "llm_safety_steps": list(result.get("safety_steps", [])),
            "scam_type": str(result.get("scam_type", "")),
            **_trace(state, "LLM Analysis Agent", f"Groq structured analysis score {result.get('score', 0)}/100"),
        }
    except Exception as exc:
        return {
            "llm_available": False, "llm_error": type(exc).__name__,
            **_trace(state, "LLM Analysis Agent (fallback)", "LLM available nahi, rules engine se kaam jari raha"),
        }


def critic_agent(state: ScamState) -> ScamState:
    if not state.get("llm_available"):
        note = "Sirf rules engine available hai, is liye report transparent evidence par based hai"
        return {
            "disagreement": 0, "needs_human_review": False, "critic_note": note,
            **_trace(state, "Critic Agent", note),
        }
    disagreement = abs(int(state.get("rules_score", 0)) - int(state.get("llm_score", 0)))
    needs_review = disagreement >= 35
    note = (
        "Rules aur LLM mein bara ikhtilaf hai, official source se human verification zaroori hai"
        if needs_review else
        "Rules aur LLM ka result qareeb hai, dono engines ek dusray ko support karte hain"
    )
    return {
        "disagreement": disagreement, "needs_human_review": needs_review,
        "critic_note": note, **_trace(state, "Critic Agent", note),
    }


def _infer_scam_type(state: ScamState) -> str:
    if state.get("scam_type") and state["scam_type"] != "No clear scam type":
        return state["scam_type"]
    text = state["normalized_message"]
    patterns = [
        ("OTP / bank impersonation fraud", r"otp|pin|password|account (band|block)"),
        ("Remote access fraud", r"screen ?share|anydesk|teamviewer"),
        ("Prize / lucky draw scam", r"mubarak|inaam|lottery|prize|jeet|winner"),
        ("Parcel / customs scam", r"parcel|customs|courier|delivery"),
        ("Fake job scam", r"job|ghar bethay|part time|registration fee|online earning"),
        ("Fake loan scam", r"loan|qarz"),
        ("Investment scam", r"invest|munafa|profit|double|crypto|usdt"),
        ("Mobile account fraud", r"jazzcash|easypaisa|raast"),
        ("Utility bill scam", r"bijli|gas bill|connection kat"),
        ("Phishing link scam", r"bit\.ly|tinyurl|click|link"),
    ]
    for label, pattern in patterns:
        if re.search(pattern, text):
            return label
    return "No clear scam type"


def scoring_agent(state: ScamState) -> ScamState:
    rules_score = int(state.get("rules_score", 0))
    url_score = int(state.get("url_risk_score", 0))
    # Fraud usually combines tactics. A prize lure alone is weaker evidence
    # than prize + urgency + advance fee together, so combinations add a
    # capped interaction bonus instead of treating every flag in isolation.
    tactic_count = len(state.get("rules_tactics", []))
    interaction_bonus = min(16, max(0, tactic_count - 1) * 4)
    if state.get("sensitive_asks"):
        interaction_bonus += 6
    if state.get("brands") and state.get("links"):
        interaction_bonus += 6
    evidence_score = min(100, rules_score + url_score + interaction_bonus)

    if state.get("llm_available"):
        llm_score = int(state.get("llm_score", 0))
        final_score = round((0.55 * llm_score) + (0.45 * evidence_score))
        # Strong hard evidence must not be averaged away by a calm LLM answer.
        if evidence_score >= 70:
            final_score = max(final_score, 70)
        if state.get("needs_human_review"):
            final_score = max(final_score, round(0.75 * max(llm_score, evidence_score)))
        confidence = int(state.get("llm_confidence", 60))
        if state.get("needs_human_review"):
            confidence = min(confidence, 55)
    else:
        final_score = evidence_score
        confidence = 82 if evidence_score >= 40 or evidence_score < 10 else 68

    final_score = max(0, min(100, int(final_score)))
    verdict = verdict_for_score(final_score)
    risk_level = "High" if final_score >= 65 else "Medium" if final_score >= 40 else "Low-medium" if final_score >= 10 else "Low"

    reasons: list[str] = []
    for reason in [
        *state.get("rules_reasons", []),
        *state.get("url_findings", []),
        *state.get("llm_reasons", []),
    ]:
        if reason and reason not in reasons and reason != "Koi mashhoor red flag nahi mila":
            reasons.append(reason)
    if state.get("sensitive_asks"):
        reasons.append("Sensitive malomat mangi gayi hai: " + ", ".join(state["sensitive_asks"]))
    if not reasons:
        reasons.append("Koi mashhoor red flag nahi mila")

    tactics: list[str] = []
    for tactic in [*state.get("rules_tactics", []), *state.get("llm_tactics", [])]:
        if tactic and tactic not in tactics:
            tactics.append(tactic)

    return {
        "final_score": final_score, "score": final_score,
        "confidence": confidence, "risk_level": risk_level,
        "verdict": verdict, "scam_type": _infer_scam_type(state),
        "tactics": tactics, "reasons": reasons,
        **_trace(state, "Risk Scoring Agent", f"Final score {final_score}/100, verdict {verdict}, confidence {confidence}%"),
    }


def advisor_agent(state: ScamState) -> ScamState:
    steps: list[str] = []
    if state.get("sensitive_asks"):
        steps.append("OTP, PIN, password, CNIC ya screen access kisi ke sath share na karein")
    if state.get("links"):
        steps.append("Message wala link mat kholein; official app ya website khud type karke jayein")
    if state["verdict"] == "SCAM":
        steps.extend([
            "Sender ko reply, call back ya paisay na bhejein",
            "Bank ya company ki official helpline par khud call karke verify karein",
            "Message ka screenshot saboot ke liye rakhein, phir report karke block kar dein",
            "Agar paisay ya code share ho gaya hai to foran bank ko call karke account freeze karwayein",
        ])
    elif "SUSPICIOUS" in state["verdict"]:
        steps.extend([
            "Paisay ya malomat bhejne se pehle official number par verify karein",
            "Jaldi karne ke pressure mein faisla na karein",
            "Sender ka number aur domain official source se match karein",
        ])
    else:
        steps.extend([
            "Phir bhi sender, link aur amount ek dafa verify kar lein",
            "Koi bhi OTP ya PIN kabhi share na karein",
        ])
    for step in state.get("llm_safety_steps", []):
        if step and step not in steps:
            steps.append(step)
    return {"safety_steps": steps, **_trace(state, "Safety Advisor Agent", f"{len(steps)} practical safety steps tayyar kiye")}


def report_agent(state: ScamState) -> ScamState:
    method = "langgraph-llm+rules" if state.get("llm_available") else "langgraph-rules"
    explanation = (
        f"Ye message {state['verdict']} lagta hai. Risk score {state['score']}/100 hai "
        f"aur scam type {state['scam_type']} hai. "
        + ("Rules aur LLM dono ne analysis kiya hai. " if state.get("llm_available") else "Offline rules engine ne analysis kiya hai. ")
        + state.get("critic_note", "")
    )
    return {
        "method": method, "explanation": explanation,
        **_trace(state, "Report Agent", "Final Roman Urdu report tayyar ki"),
    }


def build_graph():
    graph = StateGraph(ScamState)
    graph.add_node("intake", intake_agent)
    graph.add_node("entities", entity_analyzer_agent)
    graph.add_node("url_risk", url_risk_agent)
    graph.add_node("rules", rules_agent)
    graph.add_node("llm", llm_agent)
    graph.add_node("critic", critic_agent)
    graph.add_node("scoring", scoring_agent)
    graph.add_node("advisor", advisor_agent)
    graph.add_node("report", report_agent)

    graph.add_edge(START, "intake")
    graph.add_edge("intake", "entities")
    graph.add_edge("entities", "url_risk")
    graph.add_edge("url_risk", "rules")
    graph.add_conditional_edges("rules", route_after_rules, {"llm": "llm", "critic": "critic"})
    graph.add_edge("llm", "critic")
    graph.add_edge("critic", "scoring")
    graph.add_edge("scoring", "advisor")
    graph.add_edge("advisor", "report")
    graph.add_edge("report", END)
    return graph.compile()


APP_GRAPH = build_graph()


def check_message_with_graph(message: str) -> dict:
    if not message or not message.strip():
        raise ValueError("Message empty hai")
    return APP_GRAPH.invoke({"message": message, "agent_trace": [], "trace_details": []})
