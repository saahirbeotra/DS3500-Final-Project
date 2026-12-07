"""Player Comps feature by Muad.

Pick a player and find the players whose stat lines look most like theirs
(points, assists, rebounds per game). Comparing the selected player's salary
to what similar players are paid shows whether the contract looks high or low
for that kind of production.
"""
import numpy as np
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

STATS = ["ppg", "apg", "rpg"]


def find_comps(rows, player, k=5, min_games=20):
    """Return (target_row, comps_df) for the k players most similar to player.

    Stats are standardized (z-scores) so points, which run much larger than
    assists or rebounds, do not dominate the distance.
    """
    df = pd.DataFrame(rows)

    if df.empty or player not in set(df["player"]):
        return None, pd.DataFrame()

    # Standardize using the whole league so the scale does not shift
    # when the games filter changes
    means = df[STATS].mean()
    stds = df[STATS].std().replace(0, 1)
    scaled = (df[STATS] - means) / stds

    target_index = df.index[df["player"] == player][0]
    target_vector = scaled.loc[target_index].to_numpy()

    df["distance"] = np.sqrt(((scaled - target_vector) ** 2).sum(axis=1))
    df["similarity"] = (100 / (1 + df["distance"])).round(1)
    df["salary_millions"] = (df["salary"] / 1_000_000).round(2)

    target = df.loc[target_index]

    pool = df[(df["player"] != player) & (df["games"] >= min_games)]
    comps = pool.sort_values("distance").head(k)

    return target, comps


def setup_feature(storage, cache):

    @router.get("/analysis/player-comps")
    def player_comps(
        player: str = Query(...),
        k: int = Query(default=5, ge=1, le=15),
        min_games: int = Query(default=20, ge=0, le=82),
    ):
        key = f"player-comps:{player}:{k}:{min_games}"
        cached = cache.get(key)

        if cached is not None:
            return cached

        rows = storage.get_players(0)
        target, comps = find_comps(rows, player, k, min_games)

        if target is None:
            raise HTTPException(
                status_code=404,
                detail=f"Player not found: {player}"
            )

        if comps.empty:
            return {
                "player": None,
                "data": [],
                "total_rows": 0,
            }

        comp_median = float(comps["salary"].median())
        salary_gap = float(target["salary"]) - comp_median

        columns = [
            "player", "team", "ppg", "apg", "rpg",
            "games", "salary_millions", "similarity",
        ]

        result = {
            "player": {
                name: target[name] for name in columns
                if name != "similarity"
            },
            "comp_median_salary_millions": round(comp_median / 1_000_000, 2),
            "salary_gap_millions": round(salary_gap / 1_000_000, 2),
            "data": comps[columns].to_dict(orient="records"),
            "total_rows": len(comps),
        }

        # numpy numbers are not JSON serializable, so convert them
        result["player"] = {
            name: value.item() if hasattr(value, "item") else value
            for name, value in result["player"].items()
        }

        cache.set(key, result, ttl=90)
        return result


def show_player_comps(api_url):
    st.header("Player Comps")

    st.write(
        "Choose a player to find the players with the most similar "
        "points, assists, and rebounds per game, then compare what "
        "each of them is paid."
    )

    try:
        players_response = requests.get(
            api_url + "/players",
            timeout=10,
        )
        players_response.raise_for_status()
        names = sorted(
            row["player"] for row in players_response.json()["data"]
        )
    except requests.RequestException:
        st.error(
            "Cannot reach FastAPI. "
            "Start the server with: "
            "python -m uvicorn main:app --reload"
        )
        return

    if not names:
        st.warning("No players found. Upload a CSV using the sidebar.")
        return

    player = st.selectbox("Player", names)
    k = st.slider("Number of comps", 3, 15, 5)
    min_games = st.slider("Minimum games for comps", 0, 82, 20)

    try:
        response = requests.get(
            api_url + "/analysis/player-comps",
            params={"player": player, "k": k, "min_games": min_games},
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException:
        st.error("Unable to retrieve player comps.")
        return

    result = response.json()

    if not result["data"]:
        st.warning("No comparable players match these filters.")
        return

    target = result["player"]
    comps = pd.DataFrame(result["data"])
    gap = result["salary_gap_millions"]

    col1, col2, col3 = st.columns(3)
    col1.metric(f"{player} salary", f"${target['salary_millions']:.1f}M")
    col2.metric("Median comp salary", f"${result['comp_median_salary_millions']:.1f}M")
    col3.metric(
        "Paid vs. comps",
        f"${abs(gap):.1f}M {'more' if gap >= 0 else 'less'}",
    )

    # Selected player plus comps, in one frame for the charts
    everyone = pd.concat(
        [pd.DataFrame([target]).assign(group="Selected"),
         comps.assign(group="Comp")],
        ignore_index=True,
    )

    stats_long = everyone.melt(
        id_vars=["player", "group"],
        value_vars=["ppg", "apg", "rpg"],
        var_name="stat",
        value_name="value",
    )

    fig = px.bar(
        stats_long,
        x="player",
        y="value",
        color="stat",
        barmode="group",
        title=f"Stat Lines: {player} vs. Comps",
        labels={"player": "Player", "value": "Per game", "stat": "Stat"},
    )
    st.plotly_chart(fig, use_container_width=True)

    fig2 = px.bar(
        everyone,
        x="player",
        y="salary_millions",
        color="group",
        title="Salary: Selected Player vs. Comps",
        labels={"player": "Player", "salary_millions": "Salary ($M)", "group": ""},
    )
    fig2.add_hline(y=result["comp_median_salary_millions"], line_dash="dash")
    st.plotly_chart(fig2, use_container_width=True)

    st.dataframe(comps, use_container_width=True, hide_index=True)

    st.caption(
        "Similarity is 100 for an identical stat line and falls as stats "
        "differ. Stats are standardized so each one counts equally."
    )
