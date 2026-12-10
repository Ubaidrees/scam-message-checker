"""Scam Message Checker - Streamlit app.

Message paste karo, app batata hai: SCAM hai, shak hai ya safe lagta hai,
score aur wajah ke sath.
"""
import streamlit as st

from graph import check_message_with_graph

st.set_page_config(page_title="Scam Message Checker", page_icon="🛡️")
st.title("🛡️ Scam Message Checker")
st.write(
    "Koi mashkook SMS ya WhatsApp message aya hai? Yahan paste karo, "
    "app check karke batayegi ke ye fraud lagta hai ya nahi."
)

message = st.text_area("Message yahan paste karo:", height=150,
                       placeholder="Misal: Mubarak ho! Aap ne inaam jeet liya hai...")

if st.button("Check karo"):
    if not message.strip():
        st.warning("Pehle message to likho.")
    else:
        result = check_message_with_graph(message)
        verdict = result["verdict"]
        if verdict == "SCAM":
            st.error(f"🚨 {verdict} - Score: {result['score']}/100")
        elif "SUSPICIOUS" in verdict:
            st.warning(f"⚠️ {verdict} - Score: {result['score']}/100")
        else:
            st.success(f"✅ {verdict} - Score: {result['score']}/100")
        st.progress(result["score"] / 100)
        st.write(f"**Scam type:** {result.get('scam_type', 'Unknown')}")
        st.subheader("Wajah (reasons)")
        for reason in result["reasons"]:
            st.write("- ", reason)
        st.subheader("Ab kya karein?")
        for step in result.get("safety_steps", []):
            st.write("- ", step)
        with st.expander("LangGraph agent flow"):
            st.write(" -> ".join(result.get("agent_trace", [])))
            st.write(f"Language: {result.get('language', 'Unknown')}")
            st.write(f"Rules score: {result.get('rules_score', 0)}/100")
            if result.get("llm_available"):
                st.write(f"LLM score: {result.get('llm_score', 0)}/100")
        st.caption(f"Tareeqa: {result['method']} "
                   "(LangGraph workflow, LLM key ho to LLM, warna rules fallback)")

st.divider()
st.caption(
    "Note: Ye app madad ke liye hai, pakki guarantee nahi. OTP aur PIN "
    "kabhi kisi ke sath share na karo, chahay message kitna bhi asal lagay."
)
