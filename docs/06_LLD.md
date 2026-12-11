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
