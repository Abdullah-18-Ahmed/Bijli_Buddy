CREATE SCHEMA bijli_buddy;
REVOKE ALL ON SCHEMA bijli_buddy FROM PUBLIC;

CREATE TABLE bijli_buddy.schema_version (
    version INTEGER PRIMARY KEY
);
CREATE TABLE bijli_buddy.areas (
    id TEXT PRIMARY KEY, name TEXT UNIQUE NOT NULL CHECK(length(name) > 0)
);
CREATE TABLE bijli_buddy.household (
    id INTEGER PRIMARY KEY CHECK(id = 1), area_id TEXT NOT NULL REFERENCES bijli_buddy.areas(id),
    rate TEXT NOT NULL CHECK(CAST(rate AS NUMERIC) > 0), days INTEGER NOT NULL CHECK(days BETWEEN 1 AND 31),
    budget TEXT NOT NULL CHECK(CAST(budget AS NUMERIC) >= 0),
    language TEXT NOT NULL DEFAULT 'en' CHECK(language IN ('en','ur','roman_ur')),
    revision INTEGER NOT NULL DEFAULT 1 CHECK(revision >= 1)
);
CREATE TABLE bijli_buddy.appliances (
    id TEXT PRIMARY KEY, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES bijli_buddy.household(id),
    position BIGINT GENERATED ALWAYS AS IDENTITY,
    name TEXT NOT NULL CHECK(length(name) > 0), watts TEXT NOT NULL CHECK(CAST(watts AS NUMERIC) > 0),
    quantity INTEGER NOT NULL CHECK(quantity > 0), hours TEXT NOT NULL, min_hours TEXT NOT NULL DEFAULT '0',
    protected INTEGER NOT NULL DEFAULT 0 CHECK(protected IN (0,1)),
    CHECK(CAST(min_hours AS NUMERIC) >= 0 AND CAST(min_hours AS NUMERIC) <= CAST(hours AS NUMERIC)
          AND CAST(hours AS NUMERIC) <= 24)
);
CREATE INDEX appliances_household ON bijli_buddy.appliances(household_id);
CREATE TABLE bijli_buddy.schedules (
    area_id TEXT PRIMARY KEY REFERENCES bijli_buddy.areas(id) ON DELETE CASCADE,
    windows_json TEXT NOT NULL DEFAULT '[]' CHECK(jsonb_typeof(windows_json::jsonb) = 'array'),
    source TEXT NOT NULL CHECK(source IN ('demo','user_entered'))
);
CREATE TABLE bijli_buddy.tasks (
    id TEXT PRIMARY KEY, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES bijli_buddy.household(id),
    position BIGINT GENERATED ALWAYS AS IDENTITY,
    name TEXT NOT NULL CHECK(length(name) > 0),
    duration_min INTEGER NOT NULL CHECK(duration_min BETWEEN 1 AND 1440 AND duration_min % 15 = 0),
    earliest INTEGER NOT NULL CHECK(earliest BETWEEN 0 AND 1439 AND earliest % 15 = 0),
    preferred INTEGER NOT NULL CHECK(preferred BETWEEN 0 AND 1439 AND preferred % 15 = 0),
    latest_finish INTEGER NOT NULL CHECK(latest_finish BETWEEN 1 AND 1440 AND latest_finish % 15 = 0),
    priority INTEGER NOT NULL, CHECK(earliest <= preferred AND preferred < latest_finish)
);
CREATE INDEX tasks_household ON bijli_buddy.tasks(household_id);
CREATE TABLE bijli_buddy.reminder_settings (
    household_id INTEGER PRIMARY KEY REFERENCES bijli_buddy.household(id),
    enabled INTEGER NOT NULL DEFAULT 0 CHECK(enabled IN (0,1)),
    lead_min INTEGER NOT NULL DEFAULT 15 CHECK(lead_min IN (5,15,30))
);
CREATE TABLE bijli_buddy.reminders (
    id TEXT PRIMARY KEY, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES bijli_buddy.household(id),
    area_key TEXT NOT NULL, area TEXT NOT NULL, start_at BIGINT NOT NULL,
    due_at BIGINT NOT NULL CHECK(due_at < start_at),
    status TEXT NOT NULL DEFAULT 'pending' CHECK(status IN ('pending','due','acknowledged','expired','canceled')),
    UNIQUE(area_key,start_at)
);
CREATE INDEX reminders_due ON bijli_buddy.reminders(household_id,status,due_at,start_at);
CREATE TABLE bijli_buddy.bills (
    id TEXT PRIMARY KEY, household_id INTEGER NOT NULL DEFAULT 1 REFERENCES bijli_buddy.household(id),
    period TEXT NOT NULL CHECK(length(period) = 7), units TEXT NOT NULL CHECK(CAST(units AS NUMERIC) >= 0),
    total TEXT NOT NULL, energy_charge TEXT, taxes TEXT, adjustments TEXT, notes TEXT,
    created_at BIGINT NOT NULL DEFAULT (floor(extract(epoch FROM CURRENT_TIMESTAMP)))
);
CREATE INDEX bills_recent ON bijli_buddy.bills(household_id,period DESC,created_at DESC,id DESC);
