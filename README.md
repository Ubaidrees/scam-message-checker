# ScamShield AI

**LangGraph Multi-Agent Fraud Message Intelligence System for Pakistan**

**Course:** Python for AI, Ashri Tech (NASTP)  
**Instructor:** Sir Owais Rehmani  
**Student:** Muhammad Ubaid Idrees

ScamShield AI suspicious SMS aur WhatsApp messages ko analyse karke batata
hai ke message **SCAM**, **SUSPICIOUS** ya **LIKELY SAFE** hai. Sirf verdict
nahi milta: risk score, confidence, scam type, fraud tactics, evidence,
safety steps aur poora LangGraph agent trace bhi milta hai.

## Problem

Pakistan mein rozana OTP fraud, bank impersonation, Easypaisa/JazzCash
fraud, prize scams, parcel scams, fake jobs, fake loans aur investment fraud
ke messages aate hain. Bohat se log urgency, lalach ya dhamki ki wajah se
OTP, PIN, CNIC ya paisay bhej dete hain.

ScamShield AI ka maqsad hai ke user paisay ya malomat bhejne se pehle ek
clear, evidence-based warning dekh le.

## Main features

- Urdu, Roman Urdu aur English message analysis
- 9-agent LangGraph workflow
- Conditional LLM routing: Groq key ho to LLM node, warna offline rules
- 26 explainable Pakistani fraud red-flag rules
- Entity extraction: links, domains, phone numbers, amounts, brands aur
  sensitive asks
- URL risk analysis: short links, IP domains, punycode, risky extensions aur
  brand/domain mismatch
- Critic agent jo rules aur LLM ke disagreement ko check karta hai
- Risk score, confidence, risk level, scam type aur fraud tactics
- Roman Urdu explanation aur practical safety steps
- Batch checking with CSV upload and CSV export
- SQLite history dashboard
- JSON report download
- FastAPI backend with `/check`, `/check/batch`, `/history` and `/health`
- 48-case labelled local evaluation dataset
- Automated tests with pytest

## LangGraph architecture

```text
START
  |
  v
Intake Agent
  |
  v
Entity Analyzer Agent
  |
  v
URL Risk Agent
  |
  v
Rules Agent
  |
  +-- Groq key available --> LLM Analysis Agent --+
  |                                               |
  +-- No key / offline ---------------------------+
                                                  v
                                            Critic Agent
                                                  |
                                                  v
                                         Risk Scoring Agent
                                                  |
                                                  v
                                         Safety Advisor Agent
                                                  |
                                                  v
                                            Report Agent
                                                  |
                                                  v
                                                 END
```

Har agent ek LangGraph node hai. Sab agents ek shared `ScamState` ko read aur
update karte hain. Conditional edge decide karta hai ke LLM node chalega ya
graph seedha critic agent par jayega.

## Agents

1. **Intake Agent:** message clean karta hai aur language detect karta hai.
2. **Entity Analyzer Agent:** links, domains, phone numbers, amounts, brands
   aur sensitive asks nikalta hai.
3. **URL Risk Agent:** short link, IP domain, punycode, risky extension aur
   official-domain mismatch check karta hai.
4. **Rules Agent:** 26 weighted red flags se transparent evidence banata hai.
5. **LLM Analysis Agent:** Groq se structured JSON analysis leta hai.
6. **Critic Agent:** rules aur LLM scores compare karta hai. Bara ikhtilaf ho
   to human verification ki warning deta hai.
7. **Risk Scoring Agent:** rules, URL risk, tactic combinations aur LLM score
   ko combine karke final score banata hai.
8. **Safety Advisor Agent:** message ke mutabiq practical safety steps deta hai.
9. **Report Agent:** final Roman Urdu explanation aur method tayyar karta hai.

## Scoring

- **40 to 100:** SCAM
- **10 to 39:** SUSPICIOUS (shak hai)
- **0 to 9:** LIKELY SAFE

Score probability nahi hai. Ye transparent risk score hai jo red flags, URL
risk, fraud tactic combinations aur available ho to LLM analysis se banta hai.
Strong hard evidence ko LLM ke low score se average karke ghayab nahi kiya
jata.

## Run the Streamlit app

```bash
pip install -r requirements.txt
streamlit run app.py
```

Groq LLM ke liye `.env` file mein apni key rakhein:

```text
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

Key na ho to app offline LangGraph rules workflow se chalti hai.

## Run the FastAPI backend

```bash
uvicorn api:app --reload
```

Phir browser mein `http://127.0.0.1:8000/docs` kholein.

Example request:

```json
{
  "message": "Main bank security team se bol raha hun, OTP bhejein",
  "save_to_history": true
}
```

## Evaluation

```bash
python evaluation.py
pytest -q
```

Local labelled dataset mein 48 messages hain: 20 scam, 12 suspicious aur 16
likely safe. Current offline workflow ne is set par **48/48** correct verdict
diye.

Important honesty note: ye chhota self-made dataset hai aur rules isi project
ke development ke dauran improve hue hain. Is liye 48/48 ko real-world
accuracy ka dawa nahi samajhna chahiye. Ye sirf ye dikhata hai ke workflow
designed cases par expected behavior deta hai.

## Project structure

```text
app.py                         Streamlit user interface
api.py                         FastAPI backend
graph.py                       LangGraph agents and workflow
checker.py                     Rules engine and Groq LLM engine
storage.py                     SQLite history storage
evaluation.py                  Local evaluation runner
data/evaluation_messages.csv    Labelled evaluation messages
data/evaluation_results.csv     Generated evaluation results
tests/test_scamshield.py        Automated tests
docs/                           PRD, TRD, UI/UX, Backend Schema, HLD, LLD and viva guide
```

## Course connection

- Python functions, dictionaries, lists and regex
- APIs and structured JSON output
- LLM integration with Groq
- LangGraph state, nodes, edges and conditional routing
- Multi-agent system design
- Streamlit application development
- FastAPI backend development
- Pandas batch processing and evaluation
- SQLite database and dashboard
- Testing and honest evaluation

## Limitations

- Ye tool guarantee nahi deta ke message 100 percent safe ya scam hai.
- Rules engine naye fraud alfaaz miss kar sakta hai.
- LLM kabhi ghalat analysis de sakta hai, is liye critic aur rules evidence
  bhi rakha gaya hai.
- Official verification hamesha bank ya company ke official number se karni
  chahiye.
- OTP, PIN, password aur screen access kabhi share nahi karna chahiye.
