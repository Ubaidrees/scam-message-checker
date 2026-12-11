# High-Level Design: ScamShield AI

```text
User
  |
  +-- Streamlit UI
  |
  +-- FastAPI
        |
        v
LangGraph Workflow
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
        +-- SQLite History
        +-- JSON / CSV Export
```

## Main components
- Presentation layer: Streamlit
- API layer: FastAPI
- Agent layer: LangGraph
- Detection layer: rules engine aur Groq LLM
- Storage layer: SQLite
- Evaluation layer: labelled CSV aur pytest

## Layer responsibilities
| Layer | Responsibility |
|---|---|
| Presentation | Streamlit screens, demo samples, result cards, dashboard |
| API | FastAPI endpoints and request validation |
| Orchestration | LangGraph nodes, shared state and conditional routing |
| Detection | Rules engine, URL-pattern analysis and optional Groq LLM |
| Decision | Critic comparison, final scoring and verdict thresholds |
| Storage | SQLite history with preview, hash and metadata only |
| Evaluation | Labelled CSV evaluation and automated tests |

## Design decisions
1. **LangGraph instead of one function:** each responsibility is a separate agent, so the flow is modular, traceable and easy to extend.
2. **Rules plus LLM:** rules give transparent evidence; the LLM understands context and new wording.
3. **Critic Agent:** disagreement between engines lowers confidence instead of hiding uncertainty.
4. **Offline fallback:** the product and class demo keep working without internet or an API key.
5. **Privacy-first storage:** full messages are not stored by default.

## Deployment view
The current version runs locally: Streamlit for the UI and Uvicorn/FastAPI for the API. SQLite is a local file. A future multi-user version would move storage to PostgreSQL and host the API separately.
