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
