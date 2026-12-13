import os
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
os.environ.pop("GROQ_API_KEY", None)

from fastapi.testclient import TestClient

from api import app
from supervisor import agent_directory, run_supervisor

client = TestClient(app)

SCAM = "Main HBL security team se bol raha hun, account band ho jayega, OTP aur PIN bhejein bit.ly/hbl123"


def test_supervisor_routes_through_three_sub_agents():
    result = run_supervisor(SCAM, thread_id="test-route")
    assert result["intent"] == "check_message"
    assert result["verdict"] == "SCAM"
    decisions = [step["decision"] for step in result["supervisor_trace"]]
    assert decisions == ["route", "route", "route", "finish"]
    for tool in ("intent_router_tool", "entity_extraction_tool", "rules_engine_tool",
                 "critic_tool", "safety_advisor_tool"):
        assert tool in result["tools_used"]


def test_checkpointer_memory_answers_follow_up():
    run_supervisor(SCAM, thread_id="test-memory")
    follow = run_supervisor("why is it a scam?", thread_id="test-memory")
    assert follow["intent"] == "explain_last"
    assert "SCAM" in follow["assistant_reply"]
    other = run_supervisor("why is it a scam?", thread_id="test-other-thread")
    assert other["intent"] == "check_message"  # no memory in a fresh thread


def test_agent_directory_has_supervisor_and_sub_agents():
    directory = agent_directory()
    assert directory["supervisor"]["name"] == "Supervisor Agent"
    assert len(directory["sub_agents"]) >= 2
    assert all(sub["tools"] for sub in directory["sub_agents"])


def test_api_health_agents_check_chat_history():
    assert client.get("/health").json()["status"] == "ok"
    agents = client.get("/agents").json()
    assert agents["supervisor"]["name"] == "Supervisor Agent"

    checked = client.post("/check", json={"message": SCAM, "thread_id": "api-1"})
    assert checked.status_code == 200
    body = checked.json()
    assert body["verdict"] == "SCAM"
    assert body["supervisor_trace"]
    assert "rules_engine_tool" in body["tools_used"]

    chat = client.post("/chat", json={"message": "ab kya karun?", "thread_id": "api-1"})
    assert chat.status_code == 200
    assert chat.json()["intent"] == "safety_advice"

    history = client.get("/history")
    assert history.status_code == 200
    assert "stats" in history.json()


def test_api_validation_error_is_structured():
    response = client.post("/check", json={"message": "x"})
    assert response.status_code == 422
    assert response.json()["error"]["code"] == "validation_error"
