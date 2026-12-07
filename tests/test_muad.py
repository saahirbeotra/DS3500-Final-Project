"""Tests for Muad's Player Comps feature.

Reuses the client fixture and sample upload from test_api.py.
"""
from test_api import client, upload_sample  # noqa: F401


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
