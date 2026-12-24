from fastapi.testclient import TestClient

from conftest import OfflineProvider
import db
from main import create_app


def test_health_and_validation(client):
    health = client.get("/api/health").json()
    assert health == {"status": "ok", "db_ready": True, "ai_configured": False, "vision_configured": False,
                      "server_time": "2026-12-25T08:45:00+05:00"}
    original = client.get("/api/household").json()
    for patch in ({"days": "30"}, {"appliances": [{**original["appliances"][0], "quantity": 0}]},
                  {"appliances": [{**original["appliances"][0], "hours": 25}]}):
        assert client.put("/api/household", json={"revision": 1, **patch}).status_code == 422
    assert client.put("/api/household", json={"revision": 99, "days": 31}).status_code == 409
    assert client.get("/api/household").json() == original
    assert client.put("/api/household", json={"revision": 1, "days": 31},
                      headers={"Origin": "https://example.com"}).status_code == 403


def test_budget_apply_verifies_array(client):
    saved = client.get("/api/household").json()
    appliances = saved["appliances"]
    appliances[0]["hours"] = 2.25
    payload = {"revision": saved["revision"], "budget": 9000, "appliances": appliances}
    headers = {"X-Bijli-Action": "budget-apply"}
    invalid = {**payload, "appliances": [{**row, "hours": 9} if row["id"] == "fridge" else row for row in appliances]}
    assert client.put("/api/household", json=invalid, headers=headers).status_code == 409
    result = client.put("/api/household", json=payload, headers=headers)
    assert result.status_code == 200
    assert result.json()["appliances"][0]["hours"] == 2.25
    assert client.put("/api/household", json=payload, headers=headers).status_code == 409


def test_rollback_on_mid_write_failure(client, settings):
    saved = client.get("/api/household").json()
    with db.connect(settings.db_path, write=True) as connection:
        connection.execute("""CREATE TRIGGER fail_task BEFORE INSERT ON tasks
            BEGIN SELECT RAISE(ABORT, 'synthetic failure'); END""")
    response = client.put("/api/household", json={
        "revision": saved["revision"], "appliances": [],
        "tasks": [{**saved["tasks"][0], "name": "Failing task"}],
    })
    assert response.status_code == 503
    assert client.get("/api/household").json() == saved


def test_restart_and_restore_keeps_confirmed_bill(settings, clock):
    def session():
        return TestClient(create_app(settings, clock=clock, provider=OfflineProvider(), start_scheduler=False),
                          base_url="http://127.0.0.1:8000")

    with session() as client:
        client.post("/api/bills", json={"period": "2026-11", "units": 120, "total": 5000})
        client.put("/api/household", json={"revision": 1, "area": "Other", "days": 31})
    with session() as reopened:
        record = reopened.get("/api/household").json()
        assert record["area"] == "Other"
        assert len(record["appliances"]) == 3
        assert reopened.post("/api/demo/reset", json={"confirm": False}).status_code == 422
        restored = reopened.post("/api/demo/reset", json={"confirm": True}).json()
        assert restored["revision"] > record["revision"]
        assert restored["area"] == "Gulshan-e-Iqbal"
        assert "Other" not in restored["areas"]
        assert len(reopened.get("/api/bills").json()) == 1
