# ScamShield AI: Final Capstone

**Full-Stack Multi-Agent AI Application with a LangGraph Supervisor**

**Course:** Python for AI, Ashri Tech (NASTP)
**Instructor:** Sir Owais Rehmani
**Student:** Muhammad Ubaid Idrees
**GitHub:** https://github.com/Ubaidrees/scam-message-checker

ScamShield AI analyses suspicious SMS and WhatsApp messages in Urdu, Roman
Urdu and English, and explains whether a message looks like a **SCAM**,
**SUSPICIOUS**, or **LIKELY SAFE**, with a risk score, confidence, scam type,
fraud tactics, transparent evidence, safety steps and a full agent trace.

## Supervisor architecture

A central **Supervisor Agent** receives every query, classifies the intent,
and routes work to specialized sub-agents. Each sub-agent returns control to
the Supervisor, which decides the next step or finishes the turn.

![ScamShield AI architecture](docs/capstone-architecture.png)

| Agent | Role | Bound tools |
|---|---|---|
| **Supervisor Agent** | Intent classification, routing, progress tracking, final answer | `intent_router_tool` |
| **Message Intelligence Agent** | Cleans the message, detects language, extracts links, numbers, brands and sensitive asks, scores URL risk | `intake_tool`, `entity_extraction_tool`, `url_risk_tool` |
| **Fraud Detection Agent** | 26-rule evidence engine, conditional Groq LLM analysis, critic comparison, final risk scoring | `rules_engine_tool`, `llm_analysis_tool`, `critic_tool`, `risk_scoring_tool` |
| **Safety & Report Agent** | Practical safety steps, Roman Urdu report, SQLite history record | `safety_advisor_tool`, `report_writer_tool`, `history_writer_tool` |
| **Conversation Agent** | Follow-up answers from checkpointer memory: explanations, safety advice, history, help | `memory_tool`, `history_reader_tool` |

Inside the sub-agents, nine worker agents run as LangGraph nodes: Intake,
Entity Analyzer, URL Risk, Rules, LLM Analysis (conditional), Critic, Risk
Scoring, Safety Advisor and Report. All agents read and update one shared
state. Conversation memory uses a LangGraph **checkpointer** keyed by
`thread_id`, so follow-up questions such as "why is it a scam?" or
"ab kya karun?" are answered from the previous result in the same thread.

## Problem

Pakistan mein rozana OTP fraud, bank impersonation, Easypaisa/JazzCash fraud,
prize scams, parcel scams, fake jobs, fake loans aur investment fraud ke
messages aate hain. Urgency, lalach ya dhamki ki wajah se log OTP, PIN, CNIC
ya paisay bhej dete hain. ScamShield AI paisay ya malomat bhejne se pehle ek
clear, evidence-based warning deta hai.

## Main features

- Supervisor routing with a visible supervisor trace and tools-used list
- Chat interface with thread memory and follow-up questions
- Urdu, Roman Urdu aur English message analysis
- Conditional LLM tool: Groq key ho to LLM analysis, warna offline rules
- 26 explainable Pakistani fraud red-flag rules
- Entity extraction: links, domains, phone numbers, amounts, brands, sensitive asks
- URL risk analysis: short links, IP domains, punycode, risky extensions, brand/domain mismatch
- Critic agent that compares rules and LLM engines and flags disagreement
- Batch checking with CSV upload and CSV export
- SQLite history dashboard and JSON report download
- FastAPI backend with Pydantic validation and structured errors
- 48-case labelled local evaluation dataset and automated tests

## Setup

```bash
pip install -r requirements.txt
cp .env.example .env   # optional: add your own GROQ_API_KEY
```

`.env.example` shows every variable. No API key is hardcoded, and the app
works fully offline through the rules workflow when no key is configured.

```text
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
API_URL=http://127.0.0.1:8000
```

## Run the full stack

Terminal 1, FastAPI backend:

```bash
uvicorn api:app --reload --port 8000
```

Open `http://127.0.0.1:8000/docs` for interactive API documentation.

Terminal 2, Streamlit frontend connected to the backend:

```bash
API_URL=http://127.0.0.1:8000 streamlit run app.py
```

On Windows PowerShell:

```powershell
$env:API_URL="http://127.0.0.1:8000"; streamlit run app.py
```

If `API_URL` is not set, the frontend runs the same LangGraph workflow
directly and labels that mode honestly in the sidebar and routing panel.

## API endpoints

| Method | Endpoint | Purpose |
|---|---|---|
| GET | `/health` | Service status |
| GET | `/agents` | Supervisor and sub-agent directory with tool bindings |
| POST | `/check` | Analyse one message through supervisor routing |
| POST | `/chat` | Conversational turn with `thread_id` memory |
| POST | `/check/batch` | Analyse up to 100 messages |
| GET | `/history` | SQLite check history and stats |

Example:

```bash
curl -X POST http://127.0.0.1:8000/check \
  -H "Content-Type: application/json" \
  -d '{"message": "Main HBL security team se bol raha hun, OTP bhejein warna account band ho jayega", "thread_id": "demo-1"}'
```

The response includes the verdict, score, evidence, safety steps, the
supervisor trace, the tools used and the full worker-agent trace. Validation
and server errors return a structured body:
`{"error": {"code": "...", "message": "..."}}`.

## Sample prompts

1. `Main HBL security team se bol raha hun. Aap ka account band ho jayega. Foran apna OTP aur PIN code bhejein.`
2. `Mubarak ho! Aap ne 10 lakh inaam jeet liya hai. Processing fee bhejein aur is link par click karein bit.ly/inaam123`
3. `Ghar bethay part time job, rozana income 5000 rupay. Registration fee 1500 Easypaisa par bhejein.`
4. `Assalamualaikum, kal university mein class 9 baje hai. Apni notebook lazmi le aana.`
5. Follow-ups in the same chat: `why is it a scam?` then `ab kya karun?` then `history batao`

## Scoring

- **40 to 100:** SCAM
- **10 to 39:** SUSPICIOUS (shak hai)
- **0 to 9:** LIKELY SAFE

The score is a transparent risk score, not a probability. Strong hard
evidence is never averaged away by a calm LLM answer, and a large
rules-versus-LLM disagreement lowers confidence and asks for human
verification instead of pretending certainty.

## Evaluation and tests

```bash
python evaluation.py
pytest -q
```

The local labelled dataset has 48 self-made messages: 20 scam, 12 suspicious
and 16 likely safe. The offline workflow currently scores **48/48** on this
set. Honesty note: this is a small self-authored set and the rules were
improved during development, so 48/48 is a designed-case sanity result, not
a real-world accuracy claim.

## Project structure

```text
app.py                          Streamlit frontend (chat, check, batch, history, architecture)
api.py                          FastAPI backend (Pydantic, structured errors)
supervisor.py                   LangGraph Supervisor, sub-agents, tools, checkpointer
graph.py                        Nine worker agents and shared ScamState
checker.py                      Rules engine and Groq LLM engine
storage.py                      SQLite history storage
evaluation.py                   Local evaluation runner
data/evaluation_messages.csv    Labelled evaluation messages
tests/                          Supervisor, API and detection tests
docs/                           PRD, TRD, UI/UX, Backend Schema, HLD, LLD, diagrams
```

## Limitations

- The tool gives an evidence-based warning, not a guarantee.
- The rules engine can miss new fraud wording; the LLM can also be wrong,
  which is why the critic and transparent evidence are kept.
- Checkpointer memory is in-process for this capstone build; a production
  deployment would use a persistent checkpointer store.
- Official verification should always happen through the bank or company
  official number. OTP, PIN, password aur screen access kabhi share na karein.
