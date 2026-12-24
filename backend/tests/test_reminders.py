def test_due_ack_and_expiry(client, clock):
    settings = client.post("/api/reminders", json={"enabled": True, "lead_min": 15})
    assert settings.json()["next_due_at"].endswith("08:45:00+05:00")
    events = client.get("/api/reminders/due").json()
    assert len(events) == 1
    identifier = events[0]["id"]
    assert client.get("/api/reminders/due").json()[0]["id"] == identifier
    for _ in range(2):
        assert client.post(f"/api/reminders/{identifier}/ack", json={}).json()["status"] == "acknowledged"
    assert client.get("/api/reminders/due").json() == []
    clock.value = clock.value.replace(hour=9, minute=0)
    assert client.get("/api/reminders/due").json() == []


def test_disable_and_change_area(client):
    client.post("/api/reminders", json={"enabled": True, "lead_min": 15})
    assert client.get("/api/reminders/due").json()
    client.post("/api/reminders", json={"enabled": False, "lead_min": 15})
    assert client.get("/api/reminders/due").json() == []
    client.post("/api/reminders", json={"enabled": True, "lead_min": 15})
    saved = client.get("/api/household").json()
    client.put("/api/household", json={"revision": saved["revision"], "area": "Saddar"})
    assert client.get("/api/reminders/due").json() == []


def test_stale_reminder_proposal(client):
    response = client.post("/api/reminders", json={"enabled": True, "lead_min": 15},
                           headers={"X-Bijli-Action": "reminder-apply", "If-Match": '"99"'})
    assert response.status_code == 409
from fastapi.testclient import TestClient

from conftest import OfflineProvider
from main import create_app




def test_lead_change_and_restart_preserve_identity(settings, clock):
    def session():
        return TestClient(create_app(settings, clock=clock, provider=OfflineProvider(), start_scheduler=False),
                          base_url="http://127.0.0.1:8000")

    with session() as client:
        client.post("/api/reminders", json={"enabled": True, "lead_min": 15})
        original = client.get("/api/reminders/due").json()[0]
        client.post("/api/reminders", json={"enabled": True, "lead_min": 5})
        assert client.get("/api/reminders/due").json() == []
    with session() as client:
        clock.value = clock.value.replace(minute=55)
        assert client.get("/api/reminders/due").json() == [original]
        clock.value = clock.value.replace(hour=9, minute=0)
        assert client.get("/api/reminders/due").json() == []
        assert client.post(f"/api/reminders/{original['id']}/ack", json={}).status_code == 409
