from contextlib import closing, contextmanager
from dataclasses import dataclass
from decimal import Decimal
import json
from pathlib import Path
import sqlite3
import unicodedata

from pydantic import TypeAdapter

import postgres_store
from postgres_store import Postgres, PostgresConnection, PostgresStorageError
from schemas import Appliance, DemoSchedule, Household, Preset, ReminderSettings, Task, minutes, wall_time

Database = Path | Postgres
Connection = sqlite3.Connection | PostgresConnection
POSTGRES_SCHEMA_VERSION = 1

SCHEMA = """
CREATE TABLE IF NOT EXISTS areas (
    id TEXT PRIMARY KEY NOT NULL, name TEXT UNIQUE NOT NULL CHECK(length(name) > 0)
);
CREATE TABLE IF NOT EXISTS household (
    id INTEGER PRIMARY KEY CHECK(id = 1), area_id TEXT NOT NULL REFERENCES areas(id),
    rate TEXT NOT NULL CHECK(CAST(rate AS REAL) > 0), days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 31),
    budget TEXT NOT NULL CHECK(CAST(budget AS REAL) >= 0),
    language TEXT NOT NULL DEFAULT 'en' CHECK(language IN ('en','ur','roman_ur')),
    revision INTEGER NOT NULL DEFAULT 1 CHECK(revision >= 1)
);
CREATE TABLE IF NOT EXISTS appliances (
    id TEXT PRIMARY KEY NOT NULL, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES household(id),
    name TEXT NOT NULL CHECK(length(name) > 0), watts TEXT NOT NULL CHECK(CAST(watts AS REAL) > 0),
    quantity INTEGER NOT NULL CHECK(quantity > 0), hours TEXT NOT NULL, min_hours TEXT NOT NULL DEFAULT '0',
    protected INTEGER NOT NULL DEFAULT 0 CHECK(protected IN (0,1)),
    CHECK(CAST(min_hours AS REAL) >= 0 AND CAST(min_hours AS REAL) <= CAST(hours AS REAL)
          AND CAST(hours AS REAL) <= 24)
);
CREATE INDEX IF NOT EXISTS appliances_household ON appliances(household_id);
CREATE TABLE IF NOT EXISTS schedules (
    area_id TEXT PRIMARY KEY NOT NULL REFERENCES areas(id) ON DELETE CASCADE,
    windows_json TEXT NOT NULL DEFAULT '[]' CHECK(json_valid(windows_json) AND json_type(windows_json) = 'array'),
    source TEXT NOT NULL CHECK(source IN ('demo','user_entered'))
);
CREATE TABLE IF NOT EXISTS tasks (
    id TEXT PRIMARY KEY NOT NULL, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES household(id),
    name TEXT NOT NULL CHECK(length(name) > 0),
    duration_min INTEGER NOT NULL CHECK(duration_min BETWEEN 1 AND 1440 AND duration_min % 15 = 0),
    earliest INTEGER NOT NULL CHECK(earliest BETWEEN 0 AND 1439 AND earliest % 15 = 0),
    preferred INTEGER NOT NULL CHECK(preferred BETWEEN 0 AND 1439 AND preferred % 15 = 0),
    latest_finish INTEGER NOT NULL CHECK(latest_finish BETWEEN 1 AND 1440 AND latest_finish % 15 = 0),
    priority INTEGER NOT NULL, CHECK(earliest <= preferred AND preferred < latest_finish)
);
CREATE INDEX IF NOT EXISTS tasks_household ON tasks(household_id);
CREATE TABLE IF NOT EXISTS reminder_settings (
    household_id INTEGER PRIMARY KEY REFERENCES household(id),
    enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
    lead_min INTEGER NOT NULL DEFAULT 15 CHECK(lead_min IN (5,15,30))
);
CREATE TABLE IF NOT EXISTS reminders (
    id TEXT PRIMARY KEY NOT NULL, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES household(id),
    area_key TEXT NOT NULL, area TEXT NOT NULL, start_at INTEGER NOT NULL,
    due_at INTEGER NOT NULL CHECK(due_at < start_at),
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','due','acknowledged','expired','canceled')),
    UNIQUE(area_key,start_at)
);
CREATE INDEX IF NOT EXISTS reminders_due ON reminders(household_id,status,due_at,start_at);
CREATE TABLE IF NOT EXISTS bills (
    id TEXT PRIMARY KEY NOT NULL, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES household(id),
    period TEXT NOT NULL CHECK(length(period) = 7), units TEXT NOT NULL CHECK(CAST(units AS REAL) >= 0),
    total TEXT NOT NULL, energy_charge TEXT, taxes TEXT, adjustments TEXT, notes TEXT,
    created_at INTEGER NOT NULL DEFAULT (unixepoch())
);
CREATE INDEX IF NOT EXISTS bills_recent ON bills(household_id,period DESC,created_at DESC,id DESC);
"""


def area_key(name: str) -> str:
    return unicodedata.normalize("NFKC", name.strip()).casefold()


@contextmanager
def connect(database: Database, *, write: bool = False):
    if isinstance(database, Postgres):
        with postgres_store.connect(database, write=write) as connection:
            yield connection
        return
    with closing(sqlite3.connect(database, timeout=3, isolation_level=None)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA busy_timeout = 3000")
        connection.execute("BEGIN IMMEDIATE" if write else "BEGIN")
        with connection:
            yield connection


@dataclass(frozen=True)
class Demo:
    household: Household
    schedules: list[DemoSchedule]


def load_demo(data_dir: Path) -> Demo:
    def read(name: str):
        return json.loads((data_dir / name).read_text(encoding="utf-8"), parse_float=Decimal)

    tariff = read("tariffs.json")
    if (tariff["source"], tariff["currency"], tariff["pricing"]) != (
        "demo", "PKR", "flat_energy_only"
    ):
        raise ValueError("Invalid demo tariff.")
    schedules = TypeAdapter(list[DemoSchedule]).validate_python(read("schedules.json"))
    areas = [schedule.area for schedule in schedules]
    if len({area_key(area) for area in areas}) != len(areas):
        raise ValueError("Demo areas must be unique.")
    household = Household(
        **read("demo.json"),
        revision=1,
        rate=tariff["rate"],
        days=tariff["days"],
        budget=tariff["budget"],
        presets=read("appliances.json"),
        areas=areas,
    )
    if household.area not in areas:
        raise ValueError("The demo area has no schedule.")
    return Demo(household, schedules)


def save_area(connection: Connection, name: str) -> str:
    identifier = area_key(name)
    connection.execute(
        "INSERT INTO areas (id,name) VALUES (?,?) ON CONFLICT(id) DO NOTHING", (identifier, name)
    )
    return identifier


def replace_appliances(connection: Connection, appliances: list[Appliance]) -> None:
    connection.execute("DELETE FROM appliances WHERE household_id = 1")
    connection.executemany(
        "INSERT INTO appliances (id,name,watts,quantity,hours,min_hours,protected) VALUES (?,?,?,?,?,?,?)",
        [
            (row.id, row.name, str(row.watts), row.quantity, str(row.hours),
             str(row.min_hours), int(row.protected))
            for row in appliances
        ],
    )


def replace_tasks(connection: Connection, tasks: list[Task]) -> None:
    connection.execute("DELETE FROM tasks WHERE household_id = 1")
    connection.executemany(
        "INSERT INTO tasks (id,name,duration_min,earliest,preferred,latest_finish,priority) VALUES (?,?,?,?,?,?,?)",
        [
            (row.id, row.name, row.duration_min, minutes(row.earliest), minutes(row.preferred),
             minutes(row.latest_finish), row.priority)
            for row in tasks
        ],
    )


def update_settings(connection: Connection, settings: ReminderSettings) -> None:
    connection.execute(
        """INSERT INTO reminder_settings (household_id,enabled,lead_min) VALUES (1,?,?)
        ON CONFLICT(household_id) DO UPDATE SET enabled=excluded.enabled, lead_min=excluded.lead_min""",
        (int(settings.enabled), settings.lead_min),
    )


def set_schedule(connection: Connection, identifier: str, windows: list, source: str):
    connection.execute(
        """INSERT INTO schedules (area_id,windows_json,source) VALUES (?,?,?)
        ON CONFLICT(area_id) DO UPDATE SET windows_json=excluded.windows_json, source=excluded.source""",
        (identifier, json.dumps([item.model_dump() for item in windows]), source),
    )


def seed_household(connection: Connection, demo: Demo, *, restore: bool = False) -> None:
    household = demo.household
    for schedule in demo.schedules:
        identifier = save_area(connection, schedule.area)
        set_schedule(connection, identifier, schedule.windows, "demo")
    params = (area_key(household.area), str(household.rate), household.days,
              str(household.budget), household.language)
    if restore:
        connection.execute(
            "UPDATE household SET area_id=?,rate=?,days=?,budget=?,language=?,revision=revision+1 WHERE id=1",
            params,
        )
        keep = [area_key(area) for area in household.areas]
        for row in connection.execute("SELECT id FROM areas").fetchall():
            if row["id"] not in keep:
                connection.execute("DELETE FROM areas WHERE id=?", (row["id"],))
        connection.execute("UPDATE reminders SET status='canceled' WHERE status IN ('pending','due')")
    else:
        connection.execute(
            "INSERT INTO household (id,area_id,rate,days,budget,language) VALUES (1,?,?,?,?,?)",
            params,
        )
    replace_appliances(connection, household.appliances)
    replace_tasks(connection, household.tasks)
    update_settings(connection, household.reminder_settings)


def postgres_schema_version(connection: PostgresConnection) -> int | None:
    if connection.execute(
        "SELECT to_regclass('bijli_buddy.schema_version') AS version_table"
    ).fetchone()["version_table"] is None:
        return None
    return connection.execute("SELECT MAX(version) AS version FROM schema_version").fetchone()["version"]


def migrate_postgres(database: Postgres, demo: Demo) -> bool:
    with connect(database, write=True) as connection:
        version = postgres_schema_version(connection)
        if version == POSTGRES_SCHEMA_VERSION:
            if connection.execute("SELECT 1 FROM household WHERE id=1").fetchone() is None:
                raise PostgresStorageError("The migrated database has no household record.")
            return False
        if version is not None:
            raise PostgresStorageError("Unsupported PostgreSQL schema version.")
        migration = Path(__file__).resolve().parent / "migrations" / "001_initial.sql"
        connection.execute(migration.read_text(encoding="utf-8"))
        seed_household(connection, demo)
        connection.execute("INSERT INTO schema_version (version) VALUES (?)", (POSTGRES_SCHEMA_VERSION,))
        return True


def initialize(path: Database, demo: Demo) -> None:
    if isinstance(path, Postgres):
        with connect(path) as connection:
            if postgres_schema_version(connection) != POSTGRES_SCHEMA_VERSION:
                raise PostgresStorageError("Run the PostgreSQL migration before starting Bijli Buddy.")
            if connection.execute("SELECT 1 FROM household WHERE id=1").fetchone() is None:
                raise PostgresStorageError("The migrated database has no household record.")
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with closing(sqlite3.connect(path, timeout=3, isolation_level=None)) as connection:
        connection.row_factory = sqlite3.Row
        connection.execute("PRAGMA foreign_keys = ON")
        connection.execute("PRAGMA journal_mode = WAL")
        if sqlite3.sqlite_version_info < (3, 38) or connection.execute(
            "SELECT json_valid('[]')"
        ).fetchone()[0] != 1:
            raise RuntimeError("SQLite 3.38+ with JSON support is required.")
        if connection.execute("PRAGMA user_version").fetchone()[0] not in {0, 1}:
            raise RuntimeError("Unsupported household database version.")
        with connection:
            connection.executescript("BEGIN IMMEDIATE;\n" + SCHEMA + "\nPRAGMA user_version = 1;")
            if connection.execute("SELECT 1 FROM household WHERE id=1").fetchone() is None:
                seed_household(connection, demo)


def check_ready(path: Database) -> bool:
    try:
        with connect(path) as connection:
            return connection.execute("SELECT 1 FROM household WHERE id=1").fetchone() is not None
    except (sqlite3.Error, PostgresStorageError):
        return False


def find_schedule(connection, identifier):
    return connection.execute(
        """SELECT schedules.source, schedules.windows_json FROM areas
        LEFT JOIN schedules ON schedules.area_id = areas.id WHERE areas.id=?""",
        (identifier,),
    ).fetchone()


def current_revision(connection) -> int:
    return connection.execute("SELECT revision FROM household WHERE id=1").fetchone()["revision"]


def increment_revision(connection) -> None:
    connection.execute("UPDATE household SET revision=revision+1 WHERE id=1")


def reminder_context(connection):
    return connection.execute(
        """SELECT areas.id AS area_key,areas.name AS area,enabled,lead_min FROM household
        JOIN areas ON areas.id=household.area_id
        JOIN reminder_settings ON reminder_settings.household_id=household.id WHERE household.id=1"""
    ).fetchone()


def reconcile_events(connection, now, area, desired):
    from uuid import uuid4

    connection.execute(
        "UPDATE reminders SET status='expired' WHERE start_at<=? AND status IN ('pending','due','canceled')",
        (now,),
    )
    for row in connection.execute(
        "SELECT id,area_key,start_at FROM reminders WHERE status IN ('pending','due')"
    ).fetchall():
        if row["area_key"] != area["area_key"] or row["start_at"] not in desired:
            connection.execute("UPDATE reminders SET status='canceled' WHERE id=?", (row["id"],))
    connection.executemany(
        """INSERT INTO reminders (id,area_key,area,start_at,due_at,status) VALUES (?,?,?,?,?,?)
        ON CONFLICT(area_key,start_at) DO UPDATE SET due_at=excluded.due_at,status=excluded.status
        WHERE reminders.status NOT IN ('acknowledged','expired')""",
        [(str(uuid4()), area["area_key"], area["area"], start, due,
          "due" if due <= now else "pending") for start, due in desired.items()],
    )


def read_due_events(connection, now):
    return connection.execute(
        """SELECT id,start_at,area FROM reminders WHERE status='due'
        AND due_at<=? AND start_at>? ORDER BY due_at,id""", (now, now)
    ).fetchall()


def next_due_event(connection, now):
    row = connection.execute(
        "SELECT MIN(due_at) AS due_at FROM reminders WHERE status IN ('pending','due') AND start_at>?",
        (now,),
    ).fetchone()
    return row["due_at"]


def read_event(connection, identifier):
    return connection.execute("SELECT status FROM reminders WHERE id=?", (identifier,)).fetchone()


def mark_acknowledged(connection, identifier):
    connection.execute("UPDATE reminders SET status='acknowledged' WHERE id=?", (identifier,))


def bill_rows(connection):
    return connection.execute(
        """SELECT id,period,units,total,energy_charge,taxes,adjustments,notes FROM bills
        WHERE household_id=1 ORDER BY period DESC,created_at DESC,id DESC"""
    ).fetchall()


def insert_bill(connection, identifier, bill):
    def amount(value):
        return str(value) if value is not None else None

    connection.execute(
        """INSERT INTO bills (id,period,units,total,energy_charge,taxes,adjustments,notes)
        VALUES (?,?,?,?,?,?,?,?)""",
        (identifier, bill.period, amount(bill.units), amount(bill.total), amount(bill.energy_charge),
         amount(bill.taxes), amount(bill.adjustments), bill.notes),
    )


def area_schedules(connection):
    return connection.execute(
        """SELECT areas.name AS area,schedules.source,schedules.windows_json
        FROM areas LEFT JOIN schedules ON schedules.area_id=areas.id ORDER BY areas.name"""
    ).fetchall()


def read_household(connection: Connection, presets: list[Preset]) -> Household:
    row = connection.execute(
        """SELECT revision, areas.name AS area, rate, days, budget, language
        FROM household JOIN areas ON areas.id = household.area_id WHERE household.id=1"""
    ).fetchone()
    if row is None:
        raise sqlite3.OperationalError("Household record missing")
    profile = dict(row)
    profile["rate"] = Decimal(profile["rate"])
    profile["budget"] = Decimal(profile["budget"])
    insertion_order = "position" if isinstance(connection, PostgresConnection) else "rowid"
    appliances = []
    for row in connection.execute(
        "SELECT id,name,watts,quantity,hours,min_hours,protected FROM appliances "
        f"WHERE household_id=1 ORDER BY {insertion_order}"
    ):
        item = dict(row)
        item.update(watts=Decimal(row["watts"]), hours=Decimal(row["hours"]),
                    min_hours=Decimal(row["min_hours"]), protected=bool(row["protected"]))
        appliances.append(item)
    tasks = []
    for row in connection.execute(
        "SELECT id,name,duration_min,earliest,preferred,latest_finish,priority FROM tasks "
        f"WHERE household_id=1 ORDER BY {insertion_order}"
    ):
        item = dict(row)
        for key in ("earliest", "preferred", "latest_finish"):
            item[key] = wall_time(item[key])
        tasks.append(item)
    settings = connection.execute("SELECT enabled,lead_min FROM reminder_settings WHERE household_id=1").fetchone()
    areas = [row["name"] for row in connection.execute("SELECT name FROM areas ORDER BY name")]
    return Household(
        **profile, appliances=appliances, tasks=tasks, presets=presets, areas=areas,
        reminder_settings=ReminderSettings(enabled=bool(settings["enabled"]), lead_min=settings["lead_min"]),
    )
