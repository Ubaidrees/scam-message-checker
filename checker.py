"""Scam Message Checker - core logic.

Do tareeqe hain:
1. LLM path (Groq, Day 24 structured output): message ko JSON verdict mein
   badalta hai. Key .env mein hoti hai.
2. Rules fallback: red-flag alfaaz aur un ke number (score). Bina key ke
   bhi app isi se chalta hai, taake demo kabhi na rukay.
"""
import json
import os
import re

# Har red flag ka ek weight hai. Jitne zyada flags, utna zyada khatra.
RED_FLAGS = [
    (r"mubarak|jeet (gaye|gayi)|inaam|lottery|prize|qurra", 25, "Inaam/jeetnay ka lalach diya gaya hai"),
    (r"\botp\b|pin code|password|verification code", 30, "OTP ya PIN manga gaya hai, asal bank kabhi nahi mangta"),
    (r"cnic|shanakhti card", 15, "CNIC ki malomat mangi gayi hai"),
    (r"account (band|block|suspend)|sim band|block ho", 20, "Account ya SIM band honay ki dhamki hai"),
    (r"foran|fauri|urgent|abhi (call| rabta)|24 ghant|der na kar|limited (seats|offer)", 10, "Jaldi karne ka pressure dala gaya hai"),
    (r"click kar|is link|bit\.ly|tinyurl|t\.me/", 15, "Ajnabi link par click karne ko kaha gaya hai"),
    (r"jazzcash|easypaisa|raast", 10, "Mobile account par paisay bhejne ki baat hai"),
    (r"processing fee|advance|registration fee|token money", 20, "Pehle paisay bhejne ko kaha gaya hai (advance fee fraud)"),
    (r"parcel|customs|delivery (ruk|hold)|courier", 15, "Parcel/customs ke naam par dara ya lalach hai"),
    (r"ghar (bethay|baith)|part time job|rozana (kamayein|income)", 20, "Ghar bethay kamai wali job ka jhansa hai"),
    (r"bank|meezan|hbl|ubl|mcb|alfalah", 5, "Bank ka naam istemal hua hai, number check karna hoga"),
    (r"free (recharge|balance|internet|mb)", 15, "Muft balance/internet ka lalach hai"),
    (r"screen ?share|anydesk|teamviewer", 25, "Screen share karne ko kaha gaya hai, ye bohat khatarnak hai"),
    (r"invest|munafa|profit", 15, "Munafay ka wada hai, asal investment mein guarantee nahi hoti"),
    (r"double", 15, "Paisay double karne ka wada hai"),
    (r"(bank|security).{0,25}(team|se bol)|bol raha hun.{0,20}bank", 15, "Bank ya security team ban kar baat ki gayi hai, number asal hai ya nahi check karein"),
    (r"number darj|malomat (darj|bhej)|tafseel bhej", 10, "Apni malomat ya number darj karne ko kaha gaya hai"),
    (r"sim.{0,20}verification|verification baaki|tasdeeq", 15, "SIM verification ke naam par rabta karne ko kaha gaya hai"),
]


def rules_check(message: str) -> dict:
    """Rules wala check. Wapas: verdict, score (0-100), reasons ki list."""
    text = message.lower()
    score = 0
    reasons = []
    for pattern, weight, reason in RED_FLAGS:
        if re.search(pattern, text):
            score += weight
            reasons.append(reason)
    score = min(score, 100)
    if score >= 40:
        verdict = "SCAM"
    elif score >= 15:
        verdict = "SUSPICIOUS (shak hai)"
    else:
        verdict = "LIKELY SAFE"
    if not reasons:
        reasons.append("Koi mashhoor red flag nahi mila")
    return {"verdict": verdict, "score": score, "reasons": reasons, "method": "rules"}


def llm_check(message: str) -> dict:
    """Groq LLM se structured (JSON) verdict. Key na ho to exception."""
    from dotenv import load_dotenv
    from groq import Groq

    load_dotenv()
    key = os.getenv("GROQ_API_KEY")
    if not key:
        raise RuntimeError("GROQ_API_KEY .env mein nahi hai")
    client = Groq(api_key=key)
    prompt = (
        "You are a fraud detection expert for Pakistan. Read this message "
        "(can be Urdu, Roman Urdu or English) and reply ONLY with JSON: "
        '{"verdict": "SCAM" or "SUSPICIOUS (shak hai)" or "LIKELY SAFE", '
        '"score": 0-100, "scam_type": "short scam type", "reasons": ["reason in Roman Urdu", ...]}. '
        "Think of OTP fraud, prize scams, Easypaisa/JazzCash fraud, parcel "
        f"scams and fake jobs.\n\nMessage: {message}"
    )
    chat = client.chat.completions.create(
        model="llama-3.3-70b-versatile",
        messages=[{"role": "user", "content": prompt}],
        response_format={"type": "json_object"},
        temperature=0,
    )
    data = json.loads(chat.choices[0].message.content)
    data["method"] = "llm"
    return data


def check_message(message: str) -> dict:
    """Pehle LLM, key ya masla ho to rules par wapas."""
    try:
        return llm_check(message)
    except Exception:
        return rules_check(message)
