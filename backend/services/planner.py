from datetime import date, datetime, timedelta

from config import KARACHI
from schemas import Slot, Task, Window, minutes
from services.household import DomainError
from services.outages import intervals_for, midnight

STEP = timedelta(minutes=15)


def overlaps(start: datetime, end: datetime, intervals) -> bool:
    return any(start < stop and end > begin for begin, stop in intervals)


def validate_previous(slots: list[Slot], start: datetime, end: datetime) -> None:
    seen = set()
    previous_end = start
    for slot in sorted(slots, key=lambda item: item.start_at):
        if (
            slot.task_id in seen or not start <= slot.start_at < slot.end_at <= end
            or slot.start_at < previous_end
            or (slot.start_at - start) % STEP != timedelta(0)
            or (slot.end_at - start) % STEP != timedelta(0)
        ):
            raise DomainError(422, "invalid_previous_slots", "Review the previous schedule and try again.")
        seen.add(slot.task_id)
        previous_end = slot.end_at


def plan_day(tasks: list[Task], date: date, source: str, windows: list[Window],
             now: datetime, extra_windows: list[Window] | None = None,
             previous_slots: list[Slot] | None = None) -> dict:
    now = now.astimezone(KARACHI)
    start, end = midnight(date), midnight(date + timedelta(days=1))
    blocked = intervals_for(windows, date, extra_windows)
    cutoff = end if date < now.date() else start
    if date == now.date():
        elapsed = now - start
        cutoff = start + (elapsed // STEP + bool(elapsed % STEP)) * STEP
    previous_slots = previous_slots or []
    validate_previous(previous_slots, start, end)
    old = {slot.task_id: slot for slot in previous_slots}
    by_id = {task.id: task for task in tasks}
    placed: dict[str, Slot] = {}
    reserved = []
    interrupted = set()
    warnings = ["No schedule supplied. This plan is provisional."] if source == "missing" else []
    for identifier, slot in old.items():
        task = by_id.get(identifier)
        if task is None:
            continue
        a, b = slot.start_at, slot.end_at
        if b <= now:
            placed[identifier] = slot
        elif a < now < b:
            reserved.append((a, b))
            if overlaps(max(now, a), b, blocked):
                interrupted.add(identifier)
                warnings.append(f"{task.name} may be interrupted. Review before rescheduling.")
            else:
                placed[identifier] = slot
        elif (
            a >= start + timedelta(minutes=minutes(task.earliest))
            and b <= start + timedelta(minutes=minutes(task.latest_finish))
            and b - a == timedelta(minutes=task.duration_min)
            and not overlaps(a, b, blocked)
        ):
            placed[identifier] = slot
            reserved.append((a, b))
    unplaced = []
    for task in sorted(tasks, key=lambda row: (row.priority, minutes(row.latest_finish), row.id)):
        if task.id in placed:
            continue
        if task.id in interrupted:
            unplaced.append({"task_id": task.id, "reason": "Interrupted. Review the current placement."})
            continue
        duration = timedelta(minutes=task.duration_min)
        earliest = max(cutoff, start + timedelta(minutes=minutes(task.earliest)))
        latest = start + timedelta(minutes=minutes(task.latest_finish)) - duration
        preferred = start + timedelta(minutes=minutes(task.preferred))
        candidates = []
        while earliest <= latest:
            if not overlaps(earliest, earliest + duration, blocked + reserved):
                candidates.append(earliest)
            earliest += STEP
        if not candidates:
            unplaced.append({"task_id": task.id, "reason": "No available slot"})
            continue
        candidate = min(candidates, key=lambda instant: (abs(instant - preferred), instant))
        placed[task.id] = Slot(task_id=task.id, start_at=candidate, end_at=candidate + duration)
        reserved.append((candidate, candidate + duration))
    moved = [
        {"task_id": key, "from": previous, "to": placed.get(key)}
        for key, previous in old.items()
        if key in by_id and key not in interrupted and previous != placed.get(key)
    ]
    return {"slots": sorted(placed.values(), key=lambda slot: slot.start_at), "moved": moved,
            "unplaced": unplaced, "warnings": warnings}
