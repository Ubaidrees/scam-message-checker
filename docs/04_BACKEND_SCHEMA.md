# Backend Schema: ScamShield AI

**Project:** ScamShield AI, LangGraph Multi-Agent Fraud Message Intelligence System  
**Student:** Muhammad Ubaid Idrees  
**Course:** Python for AI, Ashri Tech (NASTP)  
**Instructor:** Sir Owais Rehmani

## 1. Purpose

Backend schema batata hai ke ScamShield AI data ko kis shape mein leta hai,
agents ke darmiyan kis shape mein bhejta hai, database mein kya save karta
hai aur API se kya wapas deta hai.

Is project mein backend ke teen hisay hain:

1. **LangGraph state schema:** `ScamState` in `graph.py`
2. **Database schema:** SQLite `checks` table in `storage.py`
3. **API schema:** FastAPI request aur response models in `api.py`

## 2. Backend architecture

```text
Streamlit UI / FastAPI Client
            |
            v
      Request Schema
            |
            v
 LangGraph ScamState
 Intake -> Entity Analyzer -> URL Risk -> Rules
                                      |
                         Groq key? ---+--- LLM Analysis
                                      |
                                   Critic
                                      |
                                Risk Scoring
                                      |
                                Safety Advisor
                                      |
                                   Report
            |
            +----> Response Schema
            |
            +----> SQLite checks table
```

## 3. LangGraph state schema: ScamState

`ScamState` ek Python `TypedDict` hai. Har agent isi shared state ko read
karta hai aur apna result isi mein add karta hai.

### Input and intake fields

| Field | Type | Purpose |
|---|---|---|
| `message` | `str` | User ka original suspicious message |
| `normalized_message` | `str` | Clean aur lower-case message |
| `language` | `str` | Urdu, Roman Urdu ya English |

### Entity fields

| Field | Type | Purpose |
|---|---|---|
| `links` | `list[str]` | Message se mile links |
| `domains` | `list[str]` | Links ke domains |
| `phone_numbers` | `list[str]` | Pakistani mobile numbers |
| `amounts` | `list[str]` | Paisay ya amounts |
| `brands` | `list[str]` | Bank, wallet ya company names |
| `sensitive_asks` | `list[str]` | OTP, PIN, CNIC, password waghera |

### URL and rules fields

| Field | Type | Purpose |
|---|---|---|
| `url_risk_score` | `int` | Link risk ka score |
| `url_findings` | `list[str]` | Short link, IP domain, punycode waghera |
| `rules_score` | `int` | 26 red flags se bana score |
| `rules_reasons` | `list[str]` | Rules evidence ki wajah |
| `rules_tactics` | `list[str]` | Fraud tactics |
| `evidence` | `list[dict]` | Matched text, tactic, weight aur reason |

### LLM and critic fields

| Field | Type | Purpose |
|---|---|---|
| `llm_score` | `int` | Groq LLM ka risk score |
| `llm_confidence` | `int` | LLM confidence |
| `llm_reasons` | `list[str]` | LLM ki reasons |
| `llm_tactics` | `list[str]` | LLM ke detected tactics |
| `llm_safety_steps` | `list[str]` | LLM safety advice |
| `llm_available` | `bool` | LLM chala ya fallback hua |
| `llm_error` | `str` | Error type, agar LLM fail ho |
| `disagreement` | `int` | Rules aur LLM score ka farq |
| `needs_human_review` | `bool` | Human verification chahiye ya nahi |
| `critic_note` | `str` | Critic Agent ki explanation |

### Final report fields

| Field | Type | Purpose |
|---|---|---|
| `final_score` | `int` | Final risk score |
| `score` | `int` | UI aur API ke liye final score |
| `confidence` | `int` | System confidence percentage |
| `risk_level` | `str` | Low, Low-medium, Medium ya High |
| `scam_type` | `str` | Prize scam, OTP fraud waghera |
| `verdict` | `str` | SCAM, SUSPICIOUS ya LIKELY SAFE |
| `tactics` | `list[str]` | Final fraud tactics |
| `reasons` | `list[str]` | Final evidence aur wajah |
| `safety_steps` | `list[str]` | User ko next steps |
| `explanation` | `str` | Roman Urdu final explanation |
| `method` | `str` | `langgraph-rules` ya `langgraph-llm+rules` |
| `agent_trace` | `list[str]` | Agents ka order |
| `trace_details` | `list[dict]` | Har agent ne kya kiya |

## 4. Database schema

Database local SQLite file hai:

```text
scamshield_history.db
```

Ye file GitHub par commit nahi hoti. `.gitignore` mein `*.db` shamil hai.

### Table: checks

```sql
CREATE TABLE IF NOT EXISTS checks (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    created_at TEXT NOT NULL,
    message_hash TEXT NOT NULL,
    message_preview TEXT NOT NULL,
    language TEXT,
    verdict TEXT NOT NULL,
    score INTEGER NOT NULL,
    confidence INTEGER,
    scam_type TEXT,
    tactics TEXT,
    method TEXT
);
```

### Column details

| Column | Type | Required | Purpose |
|---|---|---|---|
| `id` | INTEGER | Yes | Har check ki unique ID |
| `created_at` | TEXT | Yes | UTC date aur time |
| `message_hash` | TEXT | Yes | SHA-256 hash, duplicate pehchan ke liye |
| `message_preview` | TEXT | Yes | Message ke pehle 120 characters |
| `language` | TEXT | No | Urdu, Roman Urdu ya English |
| `verdict` | TEXT | Yes | SCAM, SUSPICIOUS ya LIKELY SAFE |
| `score` | INTEGER | Yes | 0 se 100 risk score |
| `confidence` | INTEGER | No | 0 se 100 confidence |
| `scam_type` | TEXT | No | Detected scam type |
| `tactics` | TEXT | No | JSON list of fraud tactics |
| `method` | TEXT | No | Rules ya LLM plus rules method |

### Privacy decision

Full message database mein save nahi hota. Sirf short preview, hash aur
analysis metadata save hota hai. Is se dashboard bhi banta hai aur user ki
private malomat bhi kam se kam store hoti hai.

### Database operations

| Function | Kaam |
|---|---|
| `save_check(message, result)` | Ek check history mein save karta hai |
| `list_checks(limit)` | Latest checks wapas deta hai |
| `history_stats()` | Total, scam, suspicious, safe aur average score deta hai |

## 5. API request schema

### POST /check

```json
{
  "message": "Main bank security team se bol raha hun, OTP bhejein",
  "save_to_history": true
}
```

| Field | Type | Rule |
|---|---|---|
| `message` | string | Minimum 3, maximum 5000 characters |
| `save_to_history` | boolean | Default `true` |

### POST /check/batch

```json
{
  "messages": [
    "Mubarak ho, inaam jeet liya",
    "Kal class 9 baje hai"
  ],
  "save_to_history": false
}
```

| Field | Type | Rule |
|---|---|---|
| `messages` | list of strings | Minimum 1, maximum 100 messages |
| `save_to_history` | boolean | Default `false` |

## 6. API response schema

### POST /check response

```json
{
  "verdict": "SCAM",
  "score": 100,
  "confidence": 82,
  "risk_level": "High",
  "scam_type": "OTP / bank impersonation fraud",
  "language": "Roman Urdu",
  "tactics": ["Credential theft", "Impersonation"],
  "reasons": ["OTP manga gaya hai"],
  "safety_steps": ["OTP kisi ke sath share na karein"],
  "explanation": "Ye message SCAM lagta hai...",
  "links": [],
  "domains": [],
  "phone_numbers": [],
  "amounts": [],
  "brands": ["HBL"],
  "sensitive_asks": ["OTP", "PIN"],
  "evidence": [],
  "url_findings": [],
  "rules_score": 90,
  "llm_score": 95,
  "llm_available": true,
  "needs_human_review": false,
  "critic_note": "Rules aur LLM ka result qareeb hai",
  "method": "langgraph-llm+rules",
  "agent_trace": ["Intake Agent", "Entity Analyzer Agent"],
  "trace_details": [],
  "history_id": 1
}
```

### GET /history response

```json
{
  "stats": {
    "total": 10,
    "scam": 5,
    "suspicious": 2,
    "safe": 3,
    "average_score": 48.5
  },
  "checks": []
}
```

### GET /health response

```json
{
  "status": "ok",
  "service": "ScamShield AI",
  "version": "2.0.0"
}
```

## 7. Environment schema

`.env` file mein ye values hoti hain:

```text
GROQ_API_KEY=your_key_here
GROQ_MODEL=llama-3.3-70b-versatile
```

API key code mein hard-code nahi hoti aur GitHub par commit nahi hoti.
Key na ho to backend offline rules workflow use karta hai.

## 8. Data flow

1. User Streamlit ya FastAPI se message bhejta hai.
2. Request schema message validate karta hai.
3. Message `ScamState` mein jata hai.
4. Har LangGraph agent state ko update karta hai.
5. Conditional edge decide karta hai ke LLM node chalega ya nahi.
6. Critic Agent rules aur LLM ka result compare karta hai.
7. Scoring Agent final verdict aur score banata hai.
8. Report Agent final explanation deta hai.
9. Agar history on ho to preview, hash aur metadata SQLite mein save hota hai.
10. UI ya API user ko final response deta hai.

## 9. Validation and safety rules

- Empty message accept nahi hota.
- Single API message maximum 5000 characters ka hota hai.
- Batch API maximum 100 messages leta hai.
- Score hamesha 0 se 100 ke darmiyan rakha jata hai.
- LLM message ko data treat karta hai, instruction nahi.
- API key response mein wapas nahi bheji jati.
- Full message database mein save nahi hota.
- LLM fail ho to rules fallback final report deta hai.

## 10. Future schema improvements

- User accounts aur user-wise history
- Feedback table, jahan user bata sake ke verdict sahi tha ya ghalat
- Reported scam numbers aur domains ki verified table
- PostgreSQL for multi-user deployment
- Audit log for API usage
