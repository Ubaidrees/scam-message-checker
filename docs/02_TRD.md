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
