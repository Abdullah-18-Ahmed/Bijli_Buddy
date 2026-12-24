from fastapi.testclient import TestClient
import pytest

from agents.provider import ProviderUnavailable
from agents.state import IntentBatch
from conftest import OfflineProvider
from main import create_app


def test_compound_local_prompt(client):
    before = client.get("/api/household").json()
    result = client.post("/api/chat", json={"message": "Mera budget 9000 hai. Kal laundry kab karun?",
                                           "language": "roman_ur"})
    assert result.status_code == 200, result.text
    reply = result.json()
    assert reply["mode"] == "local"
    assert [row["tool"] for row in reply["trace"]] == ["plan_budget", "plan_tasks"]
    assert reply["cards"][0]["data"]["proposed_cost"] == 8606.25
    assert reply["cards"][1]["data"]["slots"][0]["start_at"].endswith("08:00:00+05:00")
    assert client.get("/api/household").json() == before


@pytest.mark.parametrize("available", [True, False])
def test_provider_classification_or_fallback(settings, clock, available):
    class Controlled(OfflineProvider):
        chat_available = True
        calls = 0

        async def classify(self, message, context):
            self.calls += 1
            if not available:
                raise ProviderUnavailable
            return IntentBatch(intents=[{"kind": "estimate"}])

    provider = Controlled()
    with TestClient(create_app(settings, clock=clock, provider=provider, start_scheduler=False),
                    base_url="http://127.0.0.1:8000") as client:
        assert provider.calls == 0
        result = client.post("/api/chat", json={"message": "What would you suggest?", "language": "ur"}).json()
        assert provider.calls == 1
        assert result["mode"] == ("ai" if available else "local")
        assert result["cards"][0]["type"] == ("estimate" if available else "quick_action")


@pytest.mark.parametrize(("message", "expected"), [
    ("Estimate my bill", "estimate"), ("saving options", "savings"),
    ("outage tomorrow", "outage"), ("Laundry tomorrow", "schedule"),
    ("remind me 15 minutes", None), ("budget 0", "budget"),
])
def test_local_intents(client, message, expected):
    response = client.post("/api/chat", json={"message": message, "language": "en"})
    assert response.status_code == 200, response.text
    result = response.json()
    if expected:
        assert result["cards"][0]["type"] == expected
    else:
        assert result["actions"][0]["type"] == "set_reminders"


def test_explicit_simulation_and_bill_tools_share_verified_services(settings, clock):
    class Controlled(OfflineProvider):
        chat_available = True

        async def classify(self, message, context):
            return IntentBatch(intents=[{"kind": "simulation", "hours_by_id": {"ac": 3}},
                                        {"kind": "compare", "period": "2026-11"}])

    with TestClient(create_app(settings, clock=clock, provider=Controlled(), start_scheduler=False),
                    base_url="http://127.0.0.1:8000") as client:
        client.post("/api/bills", json={"period": "2026-10", "units": 100, "total": 10000})
        client.post("/api/bills", json={"period": "2026-11", "units": 120, "total": 12000})
        result = client.post("/api/chat", json={"message": "What changed?", "language": "en"}).json()
        assert [row["tool"] for row in result["trace"]] == ["compare_bills", "simulate_usage"]
        expected = client.post("/api/simulate", json={"hours_by_id": {"ac": 3}}).json()
        assert result["cards"][1]["data"] == expected
        assert result["cards"][0]["data"]["previous_period"] == "2026-10"
