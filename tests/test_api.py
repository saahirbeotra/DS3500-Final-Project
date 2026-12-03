
import pytest
from fastapi.testclient import TestClient

import main
from src.database import PlayerStorage


SAMPLE_CSV = b"""player,team,salary,ppg,apg,rpg,games
Stephen Curry,GSW,55761216,24.5,6.0,4.4,70
Nikola Jokic,DEN,51415938,29.6,10.2,12.7,80
Jayson Tatum,BOS,34848000,26.8,6.0,8.7,72
Example Player,NYK,5000000,8.0,2.0,3.0,10
"""


@pytest.fixture
def client(tmp_path, monkeypatch):
    test_storage = PlayerStorage(tmp_path / "test.db")

    # Keep the original storage object because Saahir's
    # feature already references it.
    monkeypatch.setattr(
        main.storage, "replace_players",
        test_storage.replace_players
    )
    monkeypatch.setattr(
        main.storage, "get_players",
        test_storage.get_players
    )
    monkeypatch.setattr(
        main.storage, "count",
        test_storage.count
    )

    main.cache.invalidate()

    yield TestClient(main.app), test_storage

    main.cache.invalidate()


def upload_sample(client):
    response = client.post(
        "/upload",
        files={
            "file": ("sample.csv", SAMPLE_CSV, "text/csv")
        },
    )
    assert response.status_code == 200
    return response


def test_upload_and_persistence(client):
    api, storage = client

    upload_sample(api)

    assert storage.count() == 4

    another = PlayerStorage(storage.path)
    assert another.count() == 4


def test_salary_performance_filter(client):
    api, storage = client

    upload_sample(api)

    response = api.get(
        "/analysis/salary-performance",
        params={"metric": "ppg", "min_games": 70},
    )

    assert response.status_code == 200
    assert response.json()["total_rows"] == 3

    assert all(
        row["games"] >= 70
        for row in response.json()["data"]
    )


def test_cache_and_invalidation(client):
    api, storage = client

    upload_sample(api)

    first = api.get(
        "/analysis/salary-performance",
        params={"metric": "ppg", "min_games": 20},
    )

    assert first.status_code == 200

    key = "salary-performance:ppg:20"
    assert main.cache.get(key) == first.json()

    second = api.get(
        "/analysis/salary-performance",
        params={"metric": "ppg", "min_games": 20},
    )

    assert second.json() == first.json()

    upload_sample(api)

    assert main.cache.get(key) is None


def test_invalid_metric(client):
    api, storage = client

    response = api.get(
        "/analysis/salary-performance",
        params={"metric": "salary"},
    )

    assert response.status_code == 400


def test_invalid_upload_preserves_data(client):
    api, storage = client

    upload_sample(api)

    response = api.post(
        "/upload",
        files={
            "file": (
                "bad.csv",
                b"player,team\nBob,BOS",
                "text/csv",
            )
        },
    )

    assert response.status_code == 400
    assert storage.count() == 4
