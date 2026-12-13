"""ScamShield AI Streamlit application.

A LangGraph multi-agent system that analyses suspicious SMS and WhatsApp
messages in Urdu, Roman Urdu and English.
"""

from __future__ import annotations

import io
import json
import os
import urllib.error
import urllib.request
import uuid

import pandas as pd
import streamlit as st

from graph import check_message_with_graph
from storage import history_stats, list_checks, save_check
from supervisor import agent_directory, run_supervisor

try:
    from dotenv import load_dotenv

    load_dotenv()
except Exception:
    pass

API_URL = os.getenv("API_URL", "").rstrip("/")

st.set_page_config(
    page_title="ScamShield AI",
    page_icon="🛡️",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown(
    """
    <style>
    .block-container { max-width: 1220px; padding-top: 2rem; }
    html, body, [class*="css"] { font-size: 18px; }
    .hero {
        padding: 1.8rem 2rem;
        border-radius: 20px;
        background: linear-gradient(120deg, #102a43, #14532d);
        color: white;
        margin-bottom: 1.2rem;
    }
    .hero h1 { margin: 0; font-size: 3rem; line-height: 1.1; }
    .hero p { margin: .6rem 0 0; font-size: 1.15rem; opacity: .95; }
    .small-note { opacity: .85; font-size: 1rem !important; }
    .stTabs [data-baseweb="tab"] { font-size: 1.05rem; padding: .8rem 1rem; }
    .stButton > button { min-height: 3.4rem; font-size: 1.1rem; font-weight: 700; }
    [data-testid="stMetricValue"] { font-size: 2rem; }
    [data-testid="stMetricLabel"] { font-size: 1rem; }
    textarea { font-size: 1.1rem !important; line-height: 1.6 !important; }
    </style>
    <div class="hero">
      <h1>🛡️ ScamShield AI</h1>
      <p>LangGraph multi-agent fraud message intelligence for Pakistan</p>
      <p class="small-note">Urdu, Roman Urdu aur English messages ka evidence-based analysis</p>
    </div>
    """,
    unsafe_allow_html=True,
)

SAMPLES = {
    "Bank OTP fraud": "Main HBL security team se bol raha hun. Aap ka account band ho jayega. Foran apna OTP aur PIN code bhejein.",
    "Prize scam": "Mubarak ho! Aap ne 10 lakh inaam jeet liya hai. Processing fee bhejein aur is link par click karein bit.ly/inaam123",
    "Fake job": "Ghar bethay part time job, rozana income 5000 rupay. Registration fee 1500 Easypaisa par bhejein.",
    "Normal message": "Assalamualaikum, kal university mein class 9 baje hai. Apni notebook lazmi le aana.",
}

with st.sidebar:
    st.header("Project")
    st.write("**Student:** Muhammad Ubaid Idrees")
    st.write("**Course:** Python for AI, Ashri Tech NASTP")
    st.write("**Instructor:** Sir Owais Rehmani")
    st.divider()
    st.subheader("Supervisor + sub-agents")
    directory = agent_directory()
    st.write(f"**🧭 {directory['supervisor']['name']}**")
    st.caption(directory["supervisor"]["role"])
    for sub in directory["sub_agents"]:
        st.write(f"**• {sub['name']}**")
        st.caption("Tools: " + ", ".join(sub["tools"]))
    st.divider()
    if API_URL:
        st.success(f"Backend mode: FastAPI connected ({API_URL})")
    else:
        st.info("Backend mode: direct local graph (API_URL set karein to FastAPI se chalega)")
    if os.getenv("GROQ_API_KEY"):
        st.success("LLM mode: live")
    else:
        st.warning("LLM mode: offline rules")
    st.caption("Groq key ho to LLM tool chalta hai. Key na ho to offline rules workflow complete report deta hai.")


def api_post(path: str, payload: dict) -> dict:
    request = urllib.request.Request(
        f"{API_URL}{path}",
        data=json.dumps(payload).encode("utf-8"),
        headers={"Content-Type": "application/json"},
        method="POST",
    )
    with urllib.request.urlopen(request, timeout=60) as response:
        return json.loads(response.read().decode("utf-8"))


def run_check(message: str, thread_id: str, save_history: bool) -> dict:
    """FastAPI backend when API_URL is set, otherwise the local graph.

    The mode actually used is labelled in the result so the UI never
    pretends the backend was called when it was not.
    """
    if API_URL:
        try:
            result = api_post(
                "/check",
                {"message": message, "thread_id": thread_id, "save_to_history": save_history},
            )
            result["backend_mode"] = f"FastAPI backend ({API_URL})"
            return result
        except (urllib.error.URLError, TimeoutError, ValueError) as exc:
            st.warning(f"FastAPI backend jawab nahi de raha ({type(exc).__name__}), local graph use kar raha hun.")
    result = run_supervisor(message, thread_id=thread_id)
    if save_history and result.get("verdict"):
        save_check(message, result)
    result["backend_mode"] = "Direct local LangGraph (FastAPI fallback)"
    return result


def route_chain(result: dict) -> str:
    route = ["Supervisor Agent"]
    for step in result.get("supervisor_trace", []):
        for sub in agent_directory()["sub_agents"]:
            if sub["name"] in step.get("detail", "") and sub["name"] not in route:
                route.append(sub["name"])
    if len(route) == 1 and result.get("active_subagent"):
        route.append(result["active_subagent"])
    return " → ".join(route)


def show_routing(result: dict) -> None:
    """Show which sub-agent/tool handled the request (capstone rubric)."""
    trace = result.get("supervisor_trace", [])
    if not trace:
        return
    st.subheader("🧭 Supervisor routing")
    st.caption(f"Backend: {result.get('backend_mode', 'local')} | Thread: {result.get('thread_id', '')[:8]}")
    route = ["Supervisor Agent"]
    for step in trace:
        detail = step.get("detail", "")
        for sub in agent_directory()["sub_agents"]:
            if sub["name"] in detail and sub["name"] not in route:
                route.append(sub["name"])
    st.write("**Route:** " + " → ".join(route))
    for step in trace:
        st.write(f"- **{step.get('decision', '')}:** {step.get('detail', '')}")
    if result.get("tools_used"):
        st.write("**Tools used:** " + ", ".join(f"`{tool}`" for tool in result["tools_used"]))


def show_result(result: dict) -> None:
    verdict = result["verdict"]
    score = int(result["score"])
    if verdict == "SCAM":
        st.error(f"🚨 {verdict} | Risk score {score}/100")
    elif "SUSPICIOUS" in verdict:
        st.warning(f"⚠️ {verdict} | Risk score {score}/100")
    else:
        st.success(f"✅ {verdict} | Risk score {score}/100")

    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Risk score", f"{score}/100")
    col2.metric("Confidence", f"{result.get('confidence', 0)}%")
    col3.metric("Risk level", result.get("risk_level", "Unknown"))
    col4.metric("Language", result.get("language", "Unknown"))
    st.progress(score / 100)
    st.write(f"**Scam type:** {result.get('scam_type', 'Unknown')}")
    st.info(result.get("explanation", ""))
    show_routing(result)

    left, right = st.columns(2)
    with left:
        st.subheader("Evidence aur wajah")
        for reason in result.get("reasons", []):
            st.write(f"- {reason}")
        if result.get("tactics"):
            st.write("**Fraud tactics:** " + ", ".join(result["tactics"]))
    with right:
        st.subheader("Ab kya karein?")
        for step in result.get("safety_steps", []):
            st.write(f"- {step}")

    with st.expander("Entities jo message se mile"):
        entity_data = {
            "Links": result.get("links", []),
            "Domains": result.get("domains", []),
            "Phone numbers": result.get("phone_numbers", []),
            "Amounts": result.get("amounts", []),
            "Brands": result.get("brands", []),
            "Sensitive asks": result.get("sensitive_asks", []),
        }
        st.json(entity_data)

    with st.expander("LangGraph agent trace"):
        trace_rows = result.get("trace_details", [])
        if trace_rows:
            st.dataframe(pd.DataFrame(trace_rows), use_container_width=True, hide_index=True)
        st.write("**Flow:** " + " → ".join(result.get("agent_trace", [])))
        st.write(f"Rules score: {result.get('rules_score', 0)}/100")
        st.write(f"URL risk score: {result.get('url_risk_score', 0)}/100")
        if result.get("llm_available"):
            st.write(f"LLM score: {result.get('llm_score', 0)}/100")
        st.write(f"Critic note: {result.get('critic_note', '')}")
        st.caption(f"Method: {result.get('method', '')}")

    report_json = json.dumps(result, ensure_ascii=False, indent=2, default=str)
    st.download_button(
        "JSON report download karein",
        data=report_json,
        file_name="scamshield-report.json",
        mime="application/json",
    )


if "thread_id" not in st.session_state:
    st.session_state.thread_id = uuid.uuid4().hex
if "chat_history" not in st.session_state:
    st.session_state.chat_history = []

chat_tab, check_tab, batch_tab, history_tab, architecture_tab = st.tabs(
    ["💬 Supervisor Chat", "🔎 Message Check", "📦 Batch Check", "📊 History Dashboard", "🧠 Architecture"]
)

with chat_tab:
    # Demo deep-link (?demo=1) seeds a real supervisor conversation so the
    # routing can be shown instantly in class, screenshots and the video.
    if st.query_params.get("demo") and not st.session_state.chat_history:
        for demo_prompt in [
            "Main HBL security team se bol raha hun. Aap ka account band ho jayega. "
            "Foran apna OTP aur PIN code bhejein bit.ly/hbl-verify",
            "why is it a scam?",
        ]:
            st.session_state.chat_history.append({"role": "user", "content": demo_prompt})
            if demo_prompt.startswith("Main HBL"):
                demo_result = run_check(demo_prompt, st.session_state.thread_id, True)
            elif API_URL:
                demo_result = api_post("/chat", {"message": demo_prompt, "thread_id": st.session_state.thread_id})
                demo_result["backend_mode"] = f"FastAPI backend ({API_URL})"
            else:
                demo_result = run_supervisor(demo_prompt, thread_id=st.session_state.thread_id)
            demo_reply = demo_result.get("assistant_reply", "")
            if demo_result.get("verdict"):
                demo_reply = (
                    f"**{demo_result['verdict']} | Risk score "
                    f"{demo_result.get('score', 0)}/100**\n\n{demo_reply}"
                )
            st.session_state.chat_history.append({
                "role": "assistant",
                "content": demo_reply,
                "routing": (
                    f"Intent: {demo_result.get('intent', '')} | Route: "
                    f"{route_chain(demo_result)} | Tools: "
                    f"{', '.join(demo_result.get('tools_used', []))} | "
                    f"Backend: {demo_result.get('backend_mode', 'direct local graph')}"
                ),
            })
    st.write(
        "Suspicious message paste karein ya follow-up poochein, jaise "
        "**why is it a scam?** ya **ab kya karun?** Supervisor Agent har "
        "query ko sahi sub-agent ko route karta hai aur thread memory "
        "pichla result yaad rakhti hai."
    )
    for turn in st.session_state.chat_history:
        with st.chat_message(turn["role"]):
            st.write(turn["content"])
            if turn.get("routing"):
                st.caption(turn["routing"])
    prompt = st.chat_input("Message paste karein ya sawal poochein...")
    if prompt:
        st.session_state.chat_history.append({"role": "user", "content": prompt})
        with st.spinner("Supervisor Agent sub-agents ko route kar raha hai..."):
            if API_URL:
                try:
                    chat_result = api_post(
                        "/chat", {"message": prompt, "thread_id": st.session_state.thread_id}
                    )
                    backend = f"FastAPI ({API_URL})"
                except (urllib.error.URLError, TimeoutError, ValueError):
                    chat_result = run_supervisor(prompt, thread_id=st.session_state.thread_id)
                    backend = "local fallback"
            else:
                chat_result = run_supervisor(prompt, thread_id=st.session_state.thread_id)
                backend = "direct local graph"
        reply = chat_result.get("assistant_reply", "")
        if chat_result.get("verdict"):
            reply = f"**{chat_result['verdict']} | Risk score {chat_result.get('score', 0)}/100**\n\n{reply}"
        routing = (
            f"Intent: {chat_result.get('intent', '')} | Route: "
            f"{route_chain(chat_result)} | Tools: "
            f"{', '.join(chat_result.get('tools_used', []))} | Backend: {backend}"
        )
        st.session_state.chat_history.append(
            {"role": "assistant", "content": reply, "routing": routing}
        )
        st.rerun()

with check_tab:
    sample_name = st.selectbox("Demo sample choose karein ya apna message likhein", ["Apna message", *SAMPLES.keys()])
    default_message = "" if sample_name == "Apna message" else SAMPLES[sample_name]
    message = st.text_area(
        "Suspicious SMS ya WhatsApp message paste karein",
        value=default_message,
        height=170,
        placeholder="Misal: Mubarak ho! Aap ne inaam jeet liya hai...",
    )
    save_history = st.checkbox("Result local history dashboard mein save karein", value=True)
    if st.button("LangGraph se check karein", type="primary", use_container_width=True):
        if not message.strip():
            st.warning("Pehle message likhein.")
        else:
            with st.spinner("Supervisor Agent sub-agents ko route kar raha hai..."):
                result = run_check(message, st.session_state.thread_id, save_history)
            if result.get("verdict"):
                show_result(result)
            else:
                st.info(result.get("assistant_reply", ""))
                show_routing(result)

with batch_tab:
    st.write("Ek waqt mein kai messages check karein. Har line ek message hogi, ya CSV upload karein jismein `message` column ho.")
    uploaded = st.file_uploader("CSV file upload karein", type=["csv"])
    batch_text = st.text_area("Ya messages yahan likhein, har line mein ek", height=180)
    if st.button("Batch check karein", type="primary"):
        messages: list[str] = []
        if uploaded is not None:
            frame = pd.read_csv(uploaded)
            if "message" not in frame.columns:
                st.error("CSV mein `message` naam ka column hona chahiye.")
            else:
                messages = frame["message"].dropna().astype(str).tolist()
        messages.extend([line.strip() for line in batch_text.splitlines() if line.strip()])
        if not messages:
            st.warning("Pehle messages dein.")
        else:
            rows = []
            for item in messages[:100]:
                result = check_message_with_graph(item)
                rows.append({
                    "message": item,
                    "verdict": result["verdict"],
                    "score": result["score"],
                    "confidence": result["confidence"],
                    "scam_type": result["scam_type"],
                    "tactics": ", ".join(result.get("tactics", [])),
                })
            output = pd.DataFrame(rows)
            st.dataframe(output, use_container_width=True, hide_index=True)
            csv_buffer = io.StringIO()
            output.to_csv(csv_buffer, index=False)
            st.download_button(
                "Batch results CSV download karein",
                data=csv_buffer.getvalue(),
                file_name="scamshield-batch-results.csv",
                mime="text/csv",
            )

with history_tab:
    stats = history_stats()
    col1, col2, col3, col4, col5 = st.columns(5)
    col1.metric("Total checks", stats["total"])
    col2.metric("Scam", stats["scam"])
    col3.metric("Suspicious", stats["suspicious"])
    col4.metric("Likely safe", stats["safe"])
    col5.metric("Average score", stats["average_score"])
    history = list_checks(limit=200)
    if history:
        frame = pd.DataFrame(history)
        st.bar_chart(frame["verdict"].value_counts())
        st.dataframe(
            frame[["created_at", "message_preview", "language", "verdict", "score", "confidence", "scam_type", "method"]],
            use_container_width=True,
            hide_index=True,
        )
    else:
        st.info("Abhi history empty hai. Pehla message check karein.")

with architecture_tab:
    st.subheader("System architecture")
    st.code(
        """User (chat / message check)
  |
  v
Streamlit Frontend ---- API_URL set ho to ----> FastAPI Backend (Pydantic)
  |                                                    |
  +---- warna direct local graph (labelled) -----------+
                                                       v
                                              Supervisor Agent
                                          (intent classify + routing)
                          +--------------------+--------------------+
                          v                    v                    v
              Message Intelligence   Fraud Detection    Safety & Report
              Intake, Entities,      Rules, LLM tool,   Advisor, Report,
              URL Risk tools         Critic, Scoring    History writer
                          +--------------------+--------------------+
                                                       |
                              Checkpointer memory (thread_id) + SQLite history""",
        language="text",
    )
    st.write(
        "Supervisor Agent har query classify karke sahi sub-agent ko route karta hai. "
        "Rules engine transparent evidence deta hai, LLM tool context samajhta hai, "
        "aur Critic dono ke ikhtilaf ko check karta hai, taake system jhooti certainty na dikhaye. "
        "Follow-up sawal checkpointer memory se jawab pate hain."
    )
    st.warning(
        "Ye tool madad ke liye hai, pakki guarantee nahi. OTP, PIN aur password kabhi share na karein."
    )
