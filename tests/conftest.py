from __future__ import annotations

from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from flood_alert.api import app
from flood_alert.config import DATA_DIR


@pytest.fixture()
def data_dir() -> Path:
    return DATA_DIR


@pytest.fixture()
def db_path(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    path = tmp_path / "test_flood_alert.db"
    monkeypatch.setattr("flood_alert.config.DB_PATH", path)
    monkeypatch.setattr("flood_alert.store.DB_PATH", path)
    monkeypatch.setattr("flood_alert.pipeline.DB_PATH", path)
    monkeypatch.setattr("flood_alert.api.DB_PATH", path)
    return path


@pytest.fixture()
def client(db_path: Path) -> TestClient:
    with TestClient(app) as test_client:
        yield test_client
