# Technical Requirements Document: ScamShield AI

## Stack
- Python
- LangGraph StateGraph
- Streamlit
- FastAPI and Pydantic
- Groq LLM API
- Pandas
- SQLite
- Pytest

## Modules
- `checker.py`: 26 weighted red flags aur structured LLM analysis
- `graph.py`: ScamState, 9 agents, conditional routing, critic aur scoring
- `app.py`: Streamlit tabs, batch, dashboard, architecture
- `api.py`: REST API
- `storage.py`: SQLite history
- `evaluation.py`: 48-case local evaluation

## Data flow
Message Intake Agent se Entity Analyzer, URL Risk, Rules, optional LLM, Critic, Scoring, Advisor aur Report Agent tak jata hai.

## Scoring
Rules score, URL risk, tactic-combination bonus aur LLM score combine hote hain. SCAM threshold 40, suspicious threshold 10 hai.

## Security
- Groq key environment variable se aati hai.
- Message ko LLM prompt mein data treat kiya jata hai, instruction nahi.
- History mein full message store nahi hota.
- Database aur `.env` Git mein commit nahi hote.

## Failure handling
LLM key missing ya API fail ho to graph rules workflow se final report banata hai.

## Technical requirements
| Area | Requirement |
|---|---|
| Language | Python 3 |
| Agent framework | LangGraph StateGraph with shared TypedDict state |
| UI | Streamlit, projector-readable layout |
| API | FastAPI with Pydantic request validation |
| LLM | Groq API, structured JSON response, optional |
| Storage | Local SQLite database |
| Data handling | Pandas for batch tables and CSV |
| Testing | Pytest automated tests and labelled evaluation CSV |
| Configuration | `.env` for GROQ_API_KEY and GROQ_MODEL |

## Performance and reliability
- Offline rules analysis should complete immediately for a single message.
- LLM failure must not break the workflow; the graph falls back to rules.
- Batch checking is capped at 100 messages to keep the demo responsive.
- API single-message input is capped at 5000 characters.

## Security requirements
- Secrets stay in `.env`, never in source code or Git history.
- The suspicious message is treated as untrusted data in the LLM prompt.
- Links are analysed by pattern only; they are not opened.
- Only a 120-character preview, SHA-256 hash and metadata are stored.

## Testing requirements
- Automated tests cover scam, suspicious and safe verdicts, graph trace and storage.
- Evaluation uses 48 labelled local messages: 20 scam, 12 suspicious, 16 safe.
- The 48/48 offline result is a workflow check, not a real-world accuracy claim.
