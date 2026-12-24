from contextlib import nullcontext
from unittest.mock import Mock

from fastapi.testclient import TestClient
import pytest

from config import load_settings
import db
from main import create_app
import postgres_store


def test_vercel_settings_select_postgres_and_allow_exact_project_origins(monkeypatch):
    monkeypatch.setattr("config.dotenv_values", lambda *_args, **_kwargs: {})
    monkeypatch.setenv("DATABASE_URL", "postgresql://test:example@localhost/test")
    monkeypatch.setenv("VERCEL", "1")
    monkeypatch.setenv("VERCEL_URL", "demo-preview.vercel.app")
    monkeypatch.setenv("VERCEL_PROJECT_PRODUCTION_URL", "demo.vercel.app")
    monkeypatch.delenv("AI_ENABLED", raising=False)
    monkeypatch.delenv("FRONTEND_ORIGIN", raising=False)
    settings = load_settings()
    assert isinstance(settings.database, postgres_store.Postgres)
    assert "example@" not in repr(settings)
    assert "example@" not in repr(settings.database)
    assert "https://demo-preview.vercel.app" in settings.allowed_origins
    assert "demo.vercel.app" in settings.allowed_hosts
    assert "*.vercel.app" not in settings.allowed_hosts
    assert not settings.ai_enabled


def test_pooler_uses_encrypted_transactions_without_preparation_or_pipelining(monkeypatch):
    raw = Mock()
    raw.transaction.return_value = nullcontext()
    open_connection = Mock(return_value=nullcontext(raw))
    monkeypatch.setattr(postgres_store.psycopg, "connect", open_connection)
    url = "postgresql://test:example@localhost:6543/test?sslmode=prefer"
    with db.connect(postgres_store.Postgres(url), write=True) as connection:
        connection.executemany("INSERT INTO items (name) VALUES (?)", [("a",), ("b",)])
    assert open_connection.call_args.kwargs["sslmode"] == "require"
    assert open_connection.call_args.kwargs["prepare_threshold"] is None
    raw.execute.assert_any_call("SELECT pg_advisory_xact_lock(67350618401934)")
    raw.execute.assert_any_call("INSERT INTO items (name) VALUES (%s)", ("a",))
    raw.execute.assert_any_call("INSERT INTO items (name) VALUES (%s)", ("b",))
    raw.cursor.assert_not_called()


def test_hosted_app_requires_database_url(settings):
    from dataclasses import replace

    with pytest.raises(RuntimeError, match="DATABASE_URL"):
        with TestClient(create_app(replace(settings, hosted=True))):
            pass


def test_api_data_is_not_publicly_cacheable(client):
    assert client.get("/api/household").headers["cache-control"] == "private, no-store"
