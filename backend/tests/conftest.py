from datetime import datetime
from pathlib import Path

from fastapi.testclient import TestClient
import pytest

from agents.provider import ProviderUnavailable
from config import KARACHI, Settings
from main import create_app


class OfflineProvider:
    chat_available = False
    vision_available = False

    async def classify(self, message, context):
        raise AssertionError("Local requests must not contact the model.")

    async def extract_bill(self, image):
        raise ProviderUnavailable


@pytest.fixture
def clock():
    class Clock:
        value = datetime(2026, 12, 25, 8, 45, tzinfo=KARACHI)

        def __call__(self):
            return self.value

    return Clock()


@pytest.fixture
def settings(tmp_path):
    return Settings(db_path=tmp_path / "test.sqlite3", data_dir=Path(__file__).resolve().parents[1] / "data")


@pytest.fixture
def client(settings, clock):
    with TestClient(create_app(settings, clock=clock, provider=OfflineProvider(), start_scheduler=False),
                    base_url="http://127.0.0.1:8000") as test_client:
        yield test_client
