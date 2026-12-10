# ScamShield AI Viva Guide

## Ek line mein project
ScamShield AI ek LangGraph multi-agent system hai jo suspicious SMS aur WhatsApp messages ko analyse karke verdict, risk score, evidence aur safety steps deta hai.

## Sir agar poochain LangGraph kyun use kiya?
Simple if-else mein saara kaam ek function mein hota. LangGraph mein har kaam alag agent node hai, shared state hai, conditional routing hai aur poora trace milta hai. Is se system modular, explainable aur expandable banta hai.

## Agents ka flow
Intake message clean karta hai. Entity Analyzer links, numbers, brands aur sensitive asks nikalta hai. URL Risk link check karta hai. Rules Agent 26 red flags se evidence banata hai. Groq key ho to LLM Agent context analysis karta hai. Critic dono engines ka ikhtilaf check karta hai. Scoring Agent final score banata hai. Safety Advisor steps deta hai. Report Agent final Roman Urdu report banata hai.

## Conditional edge kya hai?
Rules Agent ke baad graph check karta hai ke Groq API key available hai ya nahi. Key ho to LLM node chalta hai, warna graph critic par chala jata hai. Is se demo offline bhi nahi rukta.

## Critic Agent kyun hai?
LLM kabhi ghalat ho sakta hai aur rules bhi naye alfaaz miss kar sakte hain. Critic dono scores compare karta hai. Bara ikhtilaf ho to confidence kam aur human verification ki warning milti hai.

## Score kaise banta hai?
Rules score, URL risk, multiple fraud tactics ka combination bonus aur LLM score combine hote hain. 40 ya zyada SCAM, 10 se 39 SUSPICIOUS, 10 se kam LIKELY SAFE.

## Evaluation kya hai?
48 labelled local messages par offline workflow test kiya gaya: 20 scam, 12 suspicious, 16 safe. Result 48/48 correct aya. Lekin ye self-made chhota dataset hai, is liye ye real-world accuracy ka dawa nahi hai.

## Database kyun hai?
SQLite history dashboard ke liye hai. Full message store nahi hota, sirf preview, hash aur analysis metadata store hota hai.

## FastAPI kyun hai?
Taake ye system sirf Streamlit app na rahe. Koi dusri app API se message bhej kar JSON result le sakti hai.

## Limitations
Naye fraud patterns miss ho sakte hain. LLM ghalat ho sakta hai. Final verification official number se karni chahiye. OTP aur PIN kabhi share nahi karna chahiye.

## Future work
- Real labelled Pakistani fraud dataset
- Screenshot se OCR karke message check
- Urdu voice warning
- Browser extension
- Community reporting system
