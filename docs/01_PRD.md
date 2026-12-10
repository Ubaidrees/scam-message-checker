# Product Requirements Document: ScamShield AI

## Product
ScamShield AI suspicious SMS aur WhatsApp messages ka LangGraph multi-agent analysis deta hai.

## Target users
- Aam Pakistani mobile users
- Baray umar ke users jo fraud messages pehchan nahi pate
- Students aur families jo message verify karna chahte hain

## Problem
Fraud messages urgency, lalach, dhamki aur brand impersonation use karke OTP, PIN, CNIC, screen access ya paisay mangte hain.

## Goals
1. Message ko SCAM, SUSPICIOUS ya LIKELY SAFE classify karna.
2. Risk score, confidence, scam type, tactics aur evidence dena.
3. Roman Urdu mein practical safety steps dena.
4. API key na ho to bhi offline kaam karna.
5. Batch check, history dashboard aur API provide karna.

## Functional requirements
- Single message check
- Demo samples
- Batch text aur CSV check
- CSV aur JSON export
- SQLite history dashboard
- LangGraph agent trace
- FastAPI endpoints

## Non-functional requirements
- API key code mein hard-code nahi hogi.
- Full message history mein store nahi hoga, sirf preview aur metadata hoga.
- LLM fail ho to rules fallback chalega.
- Result evidence-based aur explainable hoga.

## Success criteria
- Demo messages par correct verdict
- Offline workflow complete report de
- Tests pass hon
- User ko clear safety action mile
