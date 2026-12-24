from datetime import datetime, timedelta

from config import KARACHI
import db
from schemas import ReminderSettings, Window
from services.household import DomainError, require_revision
from services.outages import continuous, instance, merge, schedule_for


def desired_events(now: datetime, windows: list[Window], lead: int) -> dict[int, int]:
    now = now.astimezone(KARACHI)
    if continuous(windows):
        return {}
    starts = merge(instance(now.date() + timedelta(days=offset), window)
                   for offset in (-1, 0, 1, 2, 3) for window in windows)
    return {int(start.timestamp()): int(start.timestamp()) - lead * 60
            for start, _ in starts if now < start <= now + timedelta(hours=48)}


def reconcile(connection, now: datetime) -> None:
    area = db.reminder_context(connection)
    desired = {}
    if area["enabled"]:
        _, windows = schedule_for(connection, area["area"])
        desired = desired_events(now, windows, area["lead_min"])
    db.reconcile_events(connection, int(now.timestamp()), area, desired)


def tick(path, now: datetime) -> None:
    with db.connect(path, write=True) as connection:
        reconcile(connection, now)


def update_settings(path, settings: ReminderSettings, now: datetime, revision: int | None = None):
    with db.connect(path, write=True) as connection:
        if revision is not None:
            require_revision(db.current_revision(connection), revision)
        saved = db.reminder_context(connection)
        if bool(saved["enabled"]) != settings.enabled or saved["lead_min"] != settings.lead_min:
            db.update_settings(connection, settings)
            db.increment_revision(connection)
        reconcile(connection, now)
        due = db.next_due_event(connection, int(now.timestamp()))
        return {**settings.model_dump(), "next_due_at": datetime.fromtimestamp(due, KARACHI) if due is not None else None}


def list_due(path, now: datetime) -> list[dict]:
    with db.connect(path, write=True) as connection:
        reconcile(connection, now)
        results = []
        for row in db.read_due_events(connection, int(now.timestamp())):
            start = datetime.fromtimestamp(row["start_at"], KARACHI)
            results.append({"id": row["id"], "start_at": start, "area": row["area"],
                            "message": f"Scheduled outage in {row['area']} starts at {start:%H:%M}."})
        return results


def acknowledge(path, identifier: str, now: datetime) -> dict:
    with db.connect(path, write=True) as connection:
        reconcile(connection, now)
        row = db.read_event(connection, identifier)
        if row is None:
            raise DomainError(404, "unknown_reminder", "This reminder no longer exists.")
        if row["status"] == "due":
            db.mark_acknowledged(connection, identifier)
        elif row["status"] != "acknowledged":
            raise DomainError(409, "reminder_unavailable", "This reminder is no longer due.")
        return {"status": "acknowledged"}
