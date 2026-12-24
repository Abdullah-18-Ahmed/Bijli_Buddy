from datetime import date, datetime, time, timedelta
import json
import sqlite3

from config import KARACHI
import db
from schemas import Window, minutes, wall_time
from services.household import DomainError, require_revision, validate_area

DAY = 1440


def merge(intervals):
    merged = []
    for start, end in sorted(intervals):
        if merged and start <= merged[-1][1]:
            merged[-1] = (merged[-1][0], max(merged[-1][1], end))
        else:
            merged.append((start, end))
    return merged


def normalize(windows: list[Window]) -> list[Window]:
    intervals = []
    for window in windows:
        start, end = minutes(window.start), minutes(window.end)
        if end < start:
            intervals.append((start, DAY))
            if end:
                intervals.append((0, end))
        else:
            intervals.append((start, end))
    spans = merge(intervals)
    if spans == [(0, DAY)]:
        return [Window(start="00:00", end="12:00"), Window(start="12:00", end="00:00")]
    if len(spans) > 1 and spans[0][0] == 0 and spans[-1][1] == DAY:
        spans = [*spans[1:-1], (spans[-1][0], spans[0][1])]
    return [Window(start=wall_time(start), end=wall_time(end % DAY)) for start, end in spans]


def schedule_for(connection: sqlite3.Connection, area: str) -> tuple[str, list[Window]]:
    identifier = validate_area(area)
    row = db.find_schedule(connection, identifier)
    if row is None:
        raise DomainError(404, "unknown_area", "Select or save an area first.")
    if row["source"] is None:
        return "missing", []
    return row["source"], normalize([Window.model_validate(item) for item in json.loads(row["windows_json"])])


def midnight(day: date) -> datetime:
    return datetime.combine(day, time.min, tzinfo=KARACHI)


def instance(day: date, window: Window) -> tuple[datetime, datetime]:
    anchor = midnight(day)
    start, end = minutes(window.start), minutes(window.end)
    return anchor + timedelta(minutes=start), anchor + timedelta(minutes=end + (DAY if end < start else 0))


def intervals_for(windows: list[Window], day: date, extra: list[Window] | None = None):
    start, end = midnight(day), midnight(day + timedelta(days=1))
    intervals = [instance(day + timedelta(days=offset), window) for offset in (-1, 0) for window in windows]
    intervals.extend(instance(day, window) for window in extra or [])
    return merge((max(start, a), min(end, b)) for a, b in intervals if a < end and b > start)


def continuous(windows: list[Window]) -> bool:
    return len(windows) == 2 and [(row.start, row.end) for row in windows] == [
        ("00:00", "12:00"), ("12:00", "00:00")
    ]


def get_day(source: str, windows: list[Window], day: date, now: datetime) -> dict:
    start, end = midnight(day), midnight(day + timedelta(days=1))
    now = now.astimezone(KARACHI)
    spans = []
    for window in windows:
        segments = []
        for offset in (-1, 0):
            a, b = instance(day + timedelta(days=offset), window)
            if a < end and b > start:
                segments.append({"start_at": max(a, start), "end_at": min(b, end)})
        spans.append({**window.model_dump(), "segments": segments})
    current = upcoming = None
    if continuous(windows):
        if day == now.date():
            current = {"start_at": None, "end_at": None}
    else:
        occurrences = merge(instance(day + timedelta(days=offset), window)
                            for offset in (-1, 0, 1, 2) for window in windows)
        for a, b in occurrences:
            occurrence = {"start_at": a, "end_at": b}
            if day == now.date() and a <= now < b:
                current = occurrence
            if upcoming is None and (a > now if day == now.date() else a >= start):
                upcoming = occurrence
    return {"source": source, "windows": spans, "current": current, "next": upcoming, "date": day}


def save_schedule(path, area: str, revision: int, windows: list[Window], now: datetime) -> dict:
    from services.reminders import reconcile

    identifier = validate_area(area)
    windows = normalize(windows)
    with db.connect(path, write=True) as connection:
        current = db.current_revision(connection)
        require_revision(current, revision)
        source, previous = schedule_for(connection, area)
        if source != "user_entered" or previous != windows:
            db.set_schedule(connection, identifier, windows, "user_entered")
            db.increment_revision(connection)
            reconcile(connection, now)
            current += 1
    return {"revision": current, "windows": windows, "source": "user_entered"}
