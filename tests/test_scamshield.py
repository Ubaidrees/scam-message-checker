import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.pop("GROQ_API_KEY", None)

from checker import rules_check
from graph import check_message_with_graph


def test_otp_bank_fraud_is_scam():
    result = check_message_with_graph(
        "Main bank security team se bol raha hun, account band ho jayega, OTP aur PIN bhejein"
    )
    assert result["verdict"] == "SCAM"
    assert result["score"] >= 40
    assert "Credential theft" in result["tactics"]
    assert "Critic Agent" in result["agent_trace"]


def test_normal_message_is_likely_safe():
    result = check_message_with_graph("Kal class 9 baje hai, notebook le aana")
    assert result["verdict"] == "LIKELY SAFE"
    assert result["score"] < 15


def test_short_link_adds_url_risk():
    result = check_message_with_graph("Inaam jeet liya, click karein bit.ly/free123")
    assert result["url_risk_score"] > 0
    assert result["domains"] == ["bit.ly"]


def test_rules_engine_returns_evidence():
    result = rules_check("Processing fee bhejein aur OTP dein")
    assert result["evidence"]
    assert result["score"] >= 40


def test_empty_message_is_rejected():
    try:
        check_message_with_graph("   ")
    except ValueError:
        return
    raise AssertionError("Empty message should raise ValueError")
