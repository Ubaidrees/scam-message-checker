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

## User stories
- As a mobile user, I want to paste a suspicious message and immediately know whether it is dangerous.
- As an elderly user, I want the explanation in simple Roman Urdu, not technical English.
- As a student, I want to check many messages together for a class demo or awareness activity.
- As a developer, I want an API so another app can use the same analysis engine.
- As a presenter, I want demo samples and an agent trace so the workflow can be explained live.

## In scope
- Urdu, Roman Urdu and English message analysis
- Prize, OTP, bank impersonation, account-block, fake-job and phishing-link patterns
- Evidence, tactics, safety steps and entity extraction
- Batch checking, history dashboard and JSON/CSV export
- Optional Groq LLM analysis with offline fallback

## Out of scope
- Automatic reading of phone SMS inbox
- Official sender verification against bank or telecom databases
- Opening suspicious links or scanning destination websites
- Guaranteeing that a message is safe
- User accounts and public deployment in this version

## Acceptance criteria
1. A bank OTP fraud sample returns SCAM with evidence and safety steps.
2. A prize-scam sample returns SCAM and identifies prize lure or phishing tactics.
3. A normal class message returns LIKELY SAFE.
4. Without a Groq key, the app still returns a complete report.
5. Batch mode accepts up to 100 messages and exports results.
6. History dashboard shows totals and average risk score.
