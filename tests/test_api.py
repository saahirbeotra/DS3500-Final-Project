# python -m pytest tests -v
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

# --- Shared Main.py Test ----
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

# --- Salary vs. Perfomance Test ---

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


# ---- Team Payroll Efficiency ----

TEAM_CSV = b"""player,team,salary,ppg,apg,rpg,games
Player A,BOS,30000000,20.0,5.0,5.0,80
Player B,BOS,10000000,10.0,2.0,4.0,60
Player C,NYK,50000000,25.0,6.0,8.0,40
Traded Player,2TM,20000000,15.0,3.0,3.0,70
"""


def upload_teams(api):
    response = api.post(
        "/upload",
        files={"file": ("teams.csv", TEAM_CSV, "text/csv")},
    )
    assert response.status_code == 200


def test_team_payroll_totals(client):
    api, storage = client

    upload_teams(api)

    response = api.get("/analysis/team-payroll", params={"metric": "ppg"})

    assert response.status_code == 200
    body = response.json()

    # The 2TM player is excluded; BOS and NYK remain
    assert body["total_rows"] == 2
    assert body["excluded_players"] == 1

    teams = {row["team"]: row for row in body["data"]}

    # BOS: $40M payroll, 20*80 + 10*60 = 2200 points -> $18,182 per point
    assert teams["BOS"]["payroll_millions"] == 40.0
    assert teams["BOS"]["total_production"] == 2200
    assert teams["BOS"]["cost_per_unit"] == 18182

    # NYK: $50M / (25*40 = 1000 points) = $50,000 per point
    assert teams["NYK"]["cost_per_unit"] == 50000

    # Sorted most efficient first
    assert body["data"][0]["team"] == "BOS"
    assert body["data"][0]["rank"] == 1


def test_team_payroll_min_games(client):
    api, storage = client

    upload_teams(api)

    response = api.get(
        "/analysis/team-payroll",
        params={"metric": "ppg", "min_games": 70},
    )

    teams = {row["team"]: row for row in response.json()["data"]}

    assert list(teams) == ["BOS"]
    assert teams["BOS"]["players"] == 1


def test_team_payroll_cache_invalidated_on_upload(client):
    api, storage = client

    upload_teams(api)

    first = api.get("/analysis/team-payroll", params={"metric": "apg"})
    key = "team-payroll:apg:0"
    assert main.cache.get(key) == first.json()

    upload_teams(api)
    assert main.cache.get(key) is None


def test_team_payroll_invalid_metric(client):
    api, storage = client

    response = api.get("/analysis/team-payroll", params={"metric": "salary"})

    assert response.status_code == 400


def test_team_payroll_empty_database(client):
    api, storage = client

    response = api.get("/analysis/team-payroll")

    assert response.status_code == 200
    assert response.json()["data"] == []


# ---- Player Comps tests ----

def test_player_comps(client):
    api, storage = client

    upload_sample(api)

    response = api.get(
        "/analysis/player-comps",
        params={"player": "Jayson Tatum", "k": 2, "min_games": 0},
    )

    assert response.status_code == 200
    body = response.json()

    assert body["player"]["player"] == "Jayson Tatum"
    assert body["total_rows"] == 2
    assert all(row["player"] != "Jayson Tatum" for row in body["data"])

    # Comps come back most similar first
    scores = [row["similarity"] for row in body["data"]]
    assert scores == sorted(scores, reverse=True)


def test_player_comps_min_games(client):
    api, storage = client

    upload_sample(api)

    response = api.get(
        "/analysis/player-comps",
        params={"player": "Stephen Curry", "k": 5, "min_games": 70},
    )

    assert response.status_code == 200
    assert all(row["games"] >= 70 for row in response.json()["data"])


def test_player_comps_unknown_player(client):
    api, storage = client

    upload_sample(api)

    response = api.get(
        "/analysis/player-comps",
        params={"player": "Not A Player"},
    )

    assert response.status_code == 404


# ---- NBA Player Best Value Index Tests (Ian) ----

VALUE_CSV = b"""player,team,salary,ppg,apg,rpg,games
Stephen Curry,GSW,55761216,24.5,6.0,4.4,70
Nikola Jokic,DEN,51415938,29.6,10.2,12.7,80
Jayson Tatum,BOS,34848000,26.8,6.0,8.7,72
Player A,NYK,5000000,8.0,2.0,3.0,10
Player B,LAL,12000000,15.0,4.0,5.0,65
Player C,MIA,8000000,12.0,3.0,4.0,60
Player D,BOS,15000000,18.0,5.0,6.0,75
"""


def upload_value_players(api):
    response = api.post(
        "/upload",
        files={"file": ("value.csv", VALUE_CSV, "text/csv")},
    )
    assert response.status_code == 200


def test_value_index_calculation(client):
    api, storage = client

    upload_value_players(api)

    response = api.get(
        "/analysis/value-index",
        params={"min_games": 0},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["total_rows"] > 0

    for row in body["data"]:
        assert row["value_index"] == row["estimated_value"] / row["salary"]


def test_value_index_best_ranking(client):
    api, storage = client

    upload_value_players(api)

    response = api.get(
        "/analysis/value-index",
        params={"ranking": "Best Value", "min_games": 0},
    )
    assert response.status_code == 200
    scores = [row["value_index"] for row in response.json()["data"]]

    assert len(scores) > 1
    assert scores == sorted(scores, reverse=True)


def test_value_index_worst_ranking(client):
    api, storage = client

    upload_value_players(api)

    response = api.get(
        "/analysis/value-index",
        params={"ranking": "Worst Value", "min_games": 0},
    )
    assert response.status_code == 200
    scores = [row["value_index"] for row in response.json()["data"]]

    assert len(scores) > 1
    assert scores == sorted(scores)


def test_value_index_min_games(client):
    api, storage = client

    upload_value_players(api)

    response = api.get(
        "/analysis/value-index",
        params={"min_games": 70},
    )

    assert response.status_code == 200
    body = response.json()
    assert body["total_rows"] > 0
    assert all(
        row["games"] >= 70
        for row in body["data"]
    )


def test_value_index_invalid_ranking(client):
    api, storage = client

    response = api.get(
        "/analysis/value-index",
        params={"ranking": "Invalid"},
    )
    assert response.status_code == 400


def test_value_index_cache_invalidation(client):
    api, storage = client

    upload_value_players(api)

    first = api.get(
        "/analysis/value-index",
        params={"min_games": 0, "limit": 10, "ranking": "Best Value"},
    )

    assert first.status_code == 200

    key = "value-index:0:10:Best Value"
    assert main.cache.get(key) == first.json()

    second = api.get(
        "/analysis/value-index",
        params={"min_games": 0, "limit": 10, "ranking": "Best Value"},
    )

    assert second.json() == first.json()

    upload_value_players(api)
    assert main.cache.get(key) is None