# UI/UX Design: ScamShield AI

## Design goal
User ko pehli screen par hi samajh aa jaye ke message kitna dangerous hai aur ab kya karna hai.

## Screens
1. Message Check: sample selector, message box, result metrics, evidence, safety steps, entities, agent trace, JSON download.
2. Batch Check: CSV upload ya multi-line messages, result table, CSV download.
3. History Dashboard: total, scam, suspicious, safe, average score, chart aur history table.
4. Architecture: system flow aur agent explanation.

## Result design
- SCAM ke liye red alert
- SUSPICIOUS ke liye yellow warning
- LIKELY SAFE ke liye green success
- Risk score progress bar
- Confidence, risk level aur language metrics
- Evidence aur safety steps side by side

## UX principles
- Roman Urdu explanation
- Technical trace expander mein, taake aam user confuse na ho
- Demo samples ready
- Offline mode mein bhi complete result

## Layout
- Sidebar: project summary, LLM mode badge and the 9-agent list.
- Main area: title, short description and four tabs.
- Message Check tab: demo selector, message box, primary check button, verdict banner, score bar, metric cards, evidence and safety columns, entities and agent trace.
- Batch Check tab: CSV upload, multi-line input, results table and CSV download.
- History Dashboard tab: KPI cards, verdict chart and latest checks table.
- Architecture tab: workflow diagram text and agent responsibilities.

## Visual design
- Projector-readable font sizes and controlled page width.
- Red for SCAM, amber for SUSPICIOUS and green for LIKELY SAFE.
- Large primary button so the demo action is obvious.
- Technical details stay in expanders to avoid overwhelming normal users.

## Accessibility and language
- Explanation and safety steps use simple Roman Urdu.
- Verdict is never shown by colour alone; text, score and risk level are also shown.
- Demo samples let a first-time user try the product without typing a message.

## Empty and error states
- Empty message shows a clear warning instead of running analysis.
- Missing API key shows offline-rules mode instead of an error page.
- Empty history shows guidance to run a check first.
