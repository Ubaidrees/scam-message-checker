# Low-Level Design: ScamShield AI

## Shared state
`ScamState` message, language, entities, URL findings, rules evidence, LLM result, critic note, final score, verdict, tactics, reasons, safety steps aur trace rakhta hai.

## Agents
- `intake_agent`: normalize aur language detection
- `entity_analyzer_agent`: links, domains, phones, amounts, brands, sensitive asks
- `url_risk_agent`: shortener, IP, punycode, risky TLD, domain mismatch
- `rules_agent`: weighted red flags aur evidence
- `llm_agent`: Groq structured JSON
- `critic_agent`: rules/LLM disagreement
- `scoring_agent`: final score, confidence, verdict, tactics
- `advisor_agent`: safety steps
- `report_agent`: Roman Urdu explanation

## Conditional routing
`route_after_rules` Groq key check karta hai. Key ho to LLM node, warna critic node.

## Database schema
`checks` table mein created_at, message_hash, message_preview, language, verdict, score, confidence, scam_type, tactics aur method store hota hai.

## API
- `GET /health`
- `POST /check`
- `POST /check/batch`
- `GET /history`

## Module-level design
| File | Main contents |
|---|---|
| `app.py` | Streamlit layout, tabs, result rendering, batch and dashboard |
| `graph.py` | `ScamState`, 9 agent functions, routing, critic, scoring, report |
| `checker.py` | 26 weighted red-flag rules, entity helpers, Groq structured-JSON call |
| `api.py` | `CheckRequest`, `BatchRequest`, `/health`, `/check`, `/check/batch`, `/history` |
| `storage.py` | SQLite connection, `save_check`, `list_checks`, `history_stats` |
| `evaluation.py` | Runs labelled CSV through the graph and writes results |

## Scoring logic
- Rules evidence contributes weighted points.
- URL findings add link-risk points.
- Multiple tactics together add a capped combination bonus.
- Sensitive asks such as OTP or PIN and brand-plus-link combinations add risk.
- When available, the LLM score is combined without averaging away strong hard evidence.
- Final score is clamped to 0-100.
- Thresholds: 40-100 SCAM, 10-39 SUSPICIOUS, 0-9 LIKELY SAFE.

## Error handling
- Empty input is rejected before analysis.
- Missing Groq key routes the graph directly from Rules to Critic.
- LLM timeout or invalid JSON is caught and recorded as `llm_available = false`.
- API validation errors return HTTP 422 through FastAPI/Pydantic.

## Sequence for one check
1. UI or API receives the message.
2. Intake cleans text and detects language.
3. Entity Analyzer extracts links, domains, numbers, amounts, brands and sensitive asks.
4. URL Risk scores link patterns.
5. Rules Agent matches red flags and stores evidence.
6. Conditional edge runs LLM Analysis only when a Groq key exists.
7. Critic compares rules and LLM scores.
8. Scoring Agent creates verdict, confidence and risk level.
9. Safety Advisor creates next steps.
10. Report Agent writes the Roman Urdu explanation and trace.
