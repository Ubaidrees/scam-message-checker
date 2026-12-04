"""Scam Message Checker - Streamlit app.

Message paste karo, app batata hai: SCAM hai, shak hai ya safe lagta hai,
score aur wajah ke sath.
"""
import streamlit as st

from checker import check_message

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
        result = check_message(message)
        verdict = result["verdict"]
        if verdict == "SCAM":
            st.error(f"🚨 {verdict} - Score: {result['score']}/100")
        elif "SUSPICIOUS" in verdict:
            st.warning(f"⚠️ {verdict} - Score: {result['score']}/100")
        else:
            st.success(f"✅ {verdict} - Score: {result['score']}/100")
        st.progress(result["score"] / 100)
        st.subheader("Wajah (reasons)")
        for reason in result["reasons"]:
            st.write("- ", reason)
        st.caption(f"Tareeqa: {result['method']} "
                   "(LLM key ho to LLM, warna rules fallback)")

st.divider()
st.caption(
    "Note: Ye app madad ke liye hai, pakki guarantee nahi. OTP aur PIN "
    "kabhi kisi ke sath share na karo, chahay message kitna bhi asal lagay."
)
