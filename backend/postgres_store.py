"""PostgreSQL transaction adapter for the Supabase transaction pooler."""

from contextlib import contextmanager
from dataclasses import dataclass, field

import psycopg
from psycopg.conninfo import conninfo_to_dict
from psycopg.rows import dict_row


class PostgresStorageError(RuntimeError):
    """A database error safe to surface without libpq connection details."""


@dataclass(frozen=True)
class Postgres:
    url: str = field(repr=False)


class PostgresConnection:
    def __init__(self, connection: psycopg.Connection):
        self.connection = connection

    def execute(self, sql: str, params=None):
        if params is None:
            return self.connection.execute(sql)
        return self.connection.execute(sql.replace("?", "%s"), params)

    def executemany(self, sql: str, params) -> None:
        # Psycopg's executemany uses query pipelining, which the shared pooler does not support.
        statement = sql.replace("?", "%s")
        for values in params:
            self.connection.execute(statement, values)


@contextmanager
def connect(database: Postgres, *, write: bool = False):
    try:
        options = conninfo_to_dict(database.url)
        if options.get("sslmode") not in {"verify-ca", "verify-full"}:
            options["sslmode"] = "require"
        if not options.get("connect_timeout"):
            options["connect_timeout"] = "8"
        with psycopg.connect(**options, prepare_threshold=None, row_factory=dict_row) as connection:
            with connection.transaction():
                if not write:
                    connection.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ READ ONLY")
                connection.execute("SET LOCAL search_path TO bijli_buddy")
                connection.execute("SET LOCAL statement_timeout = '8s'")
                if write:
                    connection.execute("SET LOCAL lock_timeout = '3s'")
                    # Serialize single-household writes across function instances, as BEGIN IMMEDIATE
                    # does for SQLite. The pooler releases the advisory lock at transaction end.
                    connection.execute("SELECT pg_advisory_xact_lock(67350618401934)")
                yield PostgresConnection(connection)
    except psycopg.Error as error:
        detail = error.sqlstate or type(error).__name__
        raise PostgresStorageError(f"Postgres operation failed ({detail}).") from None
