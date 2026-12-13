# Final Capstone: Supervisor Architecture

**Assignment:** Full-Stack Multi-Agent AI Application (LangGraph Supervisor), 100 marks.

## What changed for the capstone

- `supervisor.py`: central Supervisor Agent with intent routing
  (`check_message`, `explain_last`, `safety_advice`, `history`, `help`),
  four specialized sub-agents with distinct tool bindings, shared state,
  LangGraph checkpointer memory keyed by `thread_id`, and structured errors.
- `api.py`: FastAPI endpoints `/health`, `/agents`, `/check`, `/chat`,
  `/check/batch`, `/history` with Pydantic request/response validation and
  structured error bodies.
- `app.py`: Supervisor Chat with follow-up questions, Message Check with a
  visible supervisor routing panel and tools-used list, Batch Check, History
  Dashboard and Architecture tabs. With `API_URL` set, the frontend calls the
  FastAPI backend; otherwise it runs the same graph directly and labels the
  mode honestly.
- `docs/capstone-architecture.png`: architecture diagram.
- `docs/screenshots/`: frontend routing screenshots and live API evidence.

## Rubric mapping

| Criterion | Marks | Evidence |
|---|---|---|
| LangGraph Supervisor & Sub-Agents Logic | 35 | `supervisor.py`, routing trace in UI/API |
| FastAPI Backend & State/Memory | 25 | `api.py`, checkpointer `thread_id` memory |
| Frontend UI & Integration | 20 | `app.py`, chat + routing screenshots |
| GitHub Repo, Docs & Video Walkthrough | 20 | README, docs/, walkthrough video |

## Honesty notes

- Screenshots and video were recorded in offline rules mode (no Groq key on
  the recording machine); the UI labels that mode on screen.
- Evaluation 48/48 is on a small self-made labelled set, not a real-world
  accuracy claim.
- Checkpointer memory is in-process in this build; production would use a
  persistent checkpointer store.
