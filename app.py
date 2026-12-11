"""ScamShield AI Streamlit application.

A LangGraph multi-agent system that analyses suspicious SMS and WhatsApp
messages in Urdu, Roman Urdu and English.
"""

from __future__ import annotations

import io
import json
import os

import pandas as pd
import streamlit as st

from graph import check_message_with_graph
from storage import history_stats, list_checks, save_check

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
    st.subheader("LangGraph agents")
    for agent in [
        "Intake Agent", "Entity Analyzer Agent", "URL Risk Agent",
        "Rules Agent", "LLM Analysis Agent", "Critic Agent",
        "Risk Scoring Agent", "Safety Advisor Agent", "Report Agent",
    ]:
        st.write(f"• {agent}")
    try:
        from dotenv import load_dotenv
        load_dotenv()
    except Exception:
        pass
    if os.getenv("GROQ_API_KEY"):
        st.success("LLM mode: live")
    else:
        st.warning("LLM mode: offline rules")
    st.caption("Groq key ho to LLM node chalta hai. Key na ho to offline rules workflow complete report deta hai.")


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


check_tab, batch_tab, history_tab, architecture_tab = st.tabs(
    ["🔎 Message Check", "📦 Batch Check", "📊 History Dashboard", "🧠 Architecture"]
)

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
            with st.spinner("Agents message analyse kar rahe hain..."):
                result = check_message_with_graph(message)
                if save_history:
                    save_check(message, result)
            show_result(result)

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
        """User
  |
  v
Streamlit UI / FastAPI
  |
  v
LangGraph StateGraph
  Intake -> Entity Analyzer -> URL Risk -> Rules
                                      |
                         Groq key? ---+--- yes -> LLM Analysis
                                      |
                                      no
                                      v
                         Critic -> Risk Scoring
                                      |
                         Safety Advisor -> Report
  |
  v
SQLite history dashboard + JSON/CSV export""",
        language="text",
    )
    st.write(
        "Rules engine transparent evidence deta hai. LLM engine context samajhta hai. "
        "Critic agent dono ke ikhtilaf ko check karta hai, taake system jhooti certainty na dikhaye."
    )
    st.warning(
        "Ye tool madad ke liye hai, pakki guarantee nahi. OTP, PIN aur password kabhi share na karein."
    )
