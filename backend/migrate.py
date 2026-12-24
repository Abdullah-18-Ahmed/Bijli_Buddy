"""Verify and initialize the demo's dedicated PostgreSQL schema."""

import argparse

from config import load_settings
import db
from postgres_store import Postgres, PostgresStorageError


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--check", action="store_true", help="Run a read-only connectivity check.")
    args = parser.parse_args()
    settings = load_settings()
    database = settings.database
    if not isinstance(database, Postgres):
        parser.exit(1, "Set DATABASE_URL for the PostgreSQL migration.\n")
    try:
        with db.connect(database) as connection:
            connection.execute("SELECT 1").fetchone()
        print("PostgreSQL connectivity verified.")
        if not args.check:
            changed = db.migrate_postgres(database, db.load_demo(settings.data_dir))
            print("Demo schema created and seeded." if changed else "Demo schema already migrated.")
    except PostgresStorageError as error:
        parser.exit(1, f"{error}\n")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
