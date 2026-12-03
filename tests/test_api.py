import pytest
from fastapi.testclient import TestClient

import main
from src.cache import SimpleCache
from src.database import PlayerStorage


@pytest.fixture
def client(tmp_path, monkeypatch):
    monkeypatch.setattr(main, "storage", PlayerStorage(tmp_path / "test.db"))
    monkeypatch.setattr(main, "cache", SimpleCache())
    return TestClient(main.app)


def upload_demo(client):
    with open("data/demo_players.csv", "rb") as file:
        response = client.post("/upload", files={"file": ("demo.csv", file, "text/csv")})
    assert response.status_code == 200
    return response


def test_upload_and_persistence(client):
    upload_demo(client)
    assert main.storage.count() == 8
    another = PlayerStorage(main.storage.path)
    assert another.count() == 8


def test_salary_performance_filter(client):
    upload_demo(client)
    response = client.get("/analysis/salary-performance", params={"metric": "ppg", "min_games": 70})
    assert response.status_code == 200
    assert response.json()["total_rows"] == 5
    assert all(row["games"] >= 70 for row in response.json()["data"])


def test_cache_and_invalidation(client):
    upload_demo(client)
    first = client.get("/analysis/salary-performance?metric=ppg&min_games=20")
    assert first.status_code == 200
    key = "salary-performance:ppg:20"
    assert main.cache.get(key) == first.json()
    second = client.get("/analysis/salary-performance?metric=ppg&min_games=20")
    assert second.json() == first.json()
    upload_demo(client)
    assert main.cache.get(key) is None


def test_invalid_metric(client):
    response = client.get("/analysis/salary-performance?metric=salary")
    assert response.status_code == 400


def test_invalid_upload_preserves_data(client):
    upload_demo(client)
    response = client.post("/upload", files={"file": ("bad.csv", b"player,team\nBob,BOS", "text/csv")})
    assert response.status_code == 400
    assert main.storage.count() == 8
