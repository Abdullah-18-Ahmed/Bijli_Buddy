from datetime import timedelta

from schemas import Window
from services.outages import normalize


def test_outage_lookup_and_overnight(client, clock):
    assert client.get("/api/outages/Other").status_code == 404
    assert client.get("/api/outages/Gulshan-e-Iqbal").json()["next"]["start_at"].endswith("09:00:00+05:00")
    saved = client.put("/api/household", json={"revision": 1, "area": "Other"}).json()
    assert client.get("/api/outages/Other").json()["source"] == "missing"
    result = client.put("/api/outages/Other", json={"revision": saved["revision"],
        "windows": [{"start": "23:00", "end": "00:30"}, {"start": "00:30", "end": "01:00"}]})
    assert result.json()["windows"] == [{"start": "23:00", "end": "01:00"}]
    clock.value = clock.value.replace(hour=0, minute=30)
    assert client.get("/api/outages/Other").json()["current"]["end_at"].endswith("01:00:00+05:00")
    clock.value = clock.value.replace(hour=1, minute=0)
    assert client.get("/api/outages/Other").json()["current"] is None
    assert client.put("/api/outages/Other", json={"revision": saved["revision"], "windows": []}).status_code == 409
    current = client.put("/api/outages/Other", json={"revision": result.json()["revision"], "windows": []})
    assert current.status_code == 200
    assert client.get("/api/outages/Other").json()["source"] == "user_entered"


def test_continuous_windows():
    assert [row.model_dump() for row in normalize([
        Window(start="00:00", end="13:00"), Window(start="11:00", end="00:00")
    ])] == [{"start": "00:00", "end": "12:00"}, {"start": "12:00", "end": "00:00"}]


def test_laundry_replan_and_undo(client, clock):
    day = (clock.value.date() + timedelta(days=1)).isoformat()
    before = client.get("/api/household").json()
    baseline = client.post("/api/smart-schedule", json={"date": day}).json()
    assert baseline["slots"][0]["start_at"].endswith("08:00:00+05:00")
    preview = client.post("/api/smart-schedule", json={"date": day, "previous_slots": baseline["slots"],
        "extra_windows": [{"start": "08:00", "end": "09:00"}]}).json()
    assert preview["slots"][0]["start_at"].endswith("11:00:00+05:00")
    assert len(preview["moved"]) == 1
    blocked = client.post("/api/smart-schedule", json={"date": day, "extra_windows": [
        {"start": "08:00", "end": "13:00"}]}).json()
    assert blocked["unplaced"] == [{"task_id": "laundry", "reason": "No available slot"}]
    assert client.post("/api/smart-schedule", json={"date": day}).json() == baseline
    assert client.get("/api/household").json() == before


def test_priority_and_still_valid_placement(client, clock):
    day = (clock.value.date() + timedelta(days=1)).isoformat()
    original = client.get("/api/household").json()
    task = original["tasks"][0]
    other = {**task, "id": "iron", "name": "Iron", "priority": 2}
    assert client.put("/api/household", json={"revision": original["revision"], "tasks": [other, task]}).status_code == 200
    plan = client.post("/api/smart-schedule", json={"date": day}).json()
    assert [slot["task_id"] for slot in plan["slots"]] == ["laundry", "iron"]
    updated = client.post("/api/smart-schedule", json={"date": day, "previous_slots": plan["slots"],
        "extra_windows": [{"start": "08:00", "end": "09:00"}]}).json()
    assert updated["slots"][0] == plan["slots"][1]
    assert updated["moved"][0]["task_id"] == "laundry"
    assert updated["moved"][0]["to"]["start_at"].endswith("12:00:00+05:00")


def test_interrupted_task_is_flagged_not_relocated(client, clock):
    clock.value = clock.value.replace(hour=8, minute=15)
    day = clock.value.date().isoformat()
    previous = [{"task_id": "laundry", "start_at": f"{day}T08:00:00+05:00", "end_at": f"{day}T09:00:00+05:00"}]
    result = client.post("/api/smart-schedule", json={"date": day, "previous_slots": previous,
        "extra_windows": [{"start": "08:30", "end": "09:00"}]}).json()
    assert result["slots"] == []
    assert "interrupted" in result["warnings"][0]
