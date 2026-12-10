# Scam Message Checker

**Course:** Python for AI, Ashri Tech (NASTP), Instructor: Sir Owais Rehmani
**Student:** Muhammad Ubaid Idrees

## Masla

Har roz logon ko fraud messages aate hain: inaam jeetne ka lalach, OTP
mangna, parcel rukne ki dhamki, ghar bethay nokri ka jhansa. Bohat se log,
khaas taur par baray umar ke, inhein asal samajh kar nuqsan utha lete
hain. Ek aisa tool hona chahiye jo message parh kar foran bata de ke
khatra hai ya nahi.

## Ye kya karta hai

Message paste karo, app deti hai:

1. **Verdict:** SCAM, SUSPICIOUS (shak hai) ya LIKELY SAFE
2. **Risk score:** 0 se 100 tak
3. **Wajah:** kin baaton par khatra laga, saaf alfaaz mein

## Kaise kaam karta hai (flow)

1. `checker.py` ka **LLM path** (Day 24 structured output, Groq) message
   se JSON verdict nikalta hai. Key `.env` mein hoti hai, code mein kabhi
   nahi.
2. **Rules fallback:** key na ho ya API ruk jaye to rules wala checker
   chalta hai: 17 red flags (inaam ka lalach, OTP/PIN mangna, account band
   ki dhamki, advance fee, ajnabi link waghera), har flag ke number hain,
   score 40 ya zyada ho to SCAM, 15 ya zyada ho to shak.
3. `app.py` Streamlit app hai: message paste karo, button dabao, verdict,
   score bar aur wajah samne.

## Sample test

`sample_messages.txt` mein 14 khud banaye hue messages hain (7 scam,
5 safe, 2 shak walay). Rules checker ne in par **14/14 durust** verdict
diye. Poori tafseel `sample_results.csv` mein hai, jo `make_samples.py`
chalane se banti hai. Ye chhota sa apna banaya hua test set hai, asal
duniya ke har fraud ko pakarna is se zyada mushkil hai.

## Chalana kaise hai

```
pip install -r requirements.txt
streamlit run app.py
```

LLM path ke liye `.env` mein `GROQ_API_KEY` rakho. Bina key ke app
rules checker se chalti hai.

## Course se taaluq

- Day 24: LLM API aur structured (JSON) output - `llm_check`
- Python basics: functions, regex, dictionaries - rules checker
- Pandas: sample results ki table aur CSV
- Streamlit jaisi chhoti app mein poora flow jorna

## LangGraph multi-agent workflow

Sir ki requirement ke mutabiq app ab LangGraph workflow use karti hai. `graph.py` mein har agent ek node hai aur `ScamState` un ke darmiyan shared state hai:

```text
Intake Agent
-> Link and Phone Analyzer
-> Rules Agent
-> LLM Analysis Agent (sirf Groq key ho to)
-> Risk Scoring Agent
-> Safety Advisor Agent
-> Report Agent
```

Conditional edge rules ke baad decide karta hai ke LLM node chalega ya graph direct scoring par jayega. Groq key na ho ya API fail ho jaye to rules fallback se final report ban jati hai, demo rukta nahi.

App final report mein verdict, score, scam type, reasons, safety steps aur LangGraph agent flow dikhati hai.
