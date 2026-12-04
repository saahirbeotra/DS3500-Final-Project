"""Team Payroll Efficiency feature by Ryan.

Groups players by team and compares each team's total payroll to the
production it got back, measured as season totals (per-game stat x games).
"""
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

METRICS = {
    "ppg": "point",
    "apg": "assist",
    "rpg": "rebound",
}

# Players traded mid-season are listed under a combined code (2TM, 3TM),
# so they cannot be assigned to a single team's payroll.
MULTI_TEAM_CODES = ("2TM", "3TM", "4TM", "TOT")


def calculate_team_payroll(rows, metric):
    df = pd.DataFrame(rows)

    if df.empty:
        return df, 0

    multi_team = df["team"].isin(MULTI_TEAM_CODES)
    excluded = int(multi_team.sum())
    df = df[~multi_team].copy()

    if df.empty:
        return df, excluded

    # Season total, so a 5-game player does not count like a full-season starter
    df["production"] = df[metric] * df["games"]

    teams = (
        df.groupby("team")
        .agg(
            players=("player", "count"),
            payroll=("salary", "sum"),
            total_production=("production", "sum"),
        )
        .reset_index()
    )

    teams = teams[teams["total_production"] > 0].copy()

    teams["cost_per_unit"] = teams["payroll"] / teams["total_production"]
    teams["payroll_millions"] = (teams["payroll"] / 1_000_000).round(2)
    teams["total_production"] = teams["total_production"].round(0)
    teams["cost_per_unit"] = teams["cost_per_unit"].round(0)

    teams = teams.sort_values("cost_per_unit").reset_index(drop=True)
    teams["rank"] = teams.index + 1

    return teams[[
        "rank",
        "team",
        "players",
        "payroll_millions",
        "total_production",
        "cost_per_unit",
    ]], excluded


def setup_feature(storage, cache):

    @router.get("/analysis/team-payroll")
    def team_payroll(
        metric: str = Query(default="ppg"),
        min_games: int = Query(default=0, ge=0, le=82),
    ):
        if metric not in METRICS:
            raise HTTPException(
                status_code=400,
                detail="Metric must be ppg, apg, or rpg"
            )

        key = f"team-payroll:{metric}:{min_games}"
        cached = cache.get(key)

        if cached is not None:
            return cached

        rows = storage.get_players(min_games)
        teams, excluded = calculate_team_payroll(rows, metric)

        result = {
            "metric": metric,
            "data": teams.to_dict(orient="records"),
            "total_rows": len(teams),
            "excluded_players": excluded,
        }

        cache.set(key, result, ttl=90)
        return result


def show_team_payroll(api_url):
    st.header("Team Payroll Efficiency")

    st.write(
        "Which teams get the most production for their money? "
        "Each team's payroll is divided by the season total of the chosen "
        "stat, giving the cost of every point, assist, or rebound."
    )

    metric = st.selectbox(
        "Production stat",
        list(METRICS),
        format_func=lambda x: {
            "ppg": "Points",
            "apg": "Assists",
            "rpg": "Rebounds",
        }[x],
        key="team_payroll_metric",
    )

    min_games = st.slider(
        "Only count players with at least this many games",
        0, 82, 0,
        key="team_payroll_min_games",
    )

    unit = METRICS[metric]

    try:
        response = requests.get(
            api_url + "/analysis/team-payroll",
            params={"metric": metric, "min_games": min_games},
            timeout=10,
        )
        response.raise_for_status()
    except requests.RequestException:
        st.error(
            "Cannot reach FastAPI. "
            "Start the server with: "
            "python -m uvicorn main:app --reload"
        )
        return

    body = response.json()
    data = body["data"]

    if not data:
        st.warning("No teams found. Upload a CSV using the sidebar.")
        return

    df = pd.DataFrame(data)

    best = df.iloc[0]
    worst = df.iloc[-1]
    league = df["payroll_millions"].sum() * 1_000_000 / df["total_production"].sum()

    col1, col2, col3 = st.columns(3)
    col1.metric("Most efficient", best["team"], f"${best['cost_per_unit']:,.0f} per {unit}", delta_color="off")
    col2.metric("Least efficient", worst["team"], f"${worst['cost_per_unit']:,.0f} per {unit}", delta_color="off")
    col3.metric("League average", f"${league:,.0f}", f"per {unit}", delta_color="off")

    fig = px.bar(
        df,
        x="team",
        y="cost_per_unit",
        title=f"Payroll Cost per {unit.title()} (lower is more efficient)",
        labels={
            "team": "Team",
            "cost_per_unit": f"Cost per {unit} ($)",
        },
        hover_data=["payroll_millions", "total_production", "players"],
    )
    fig.add_hline(
        y=league,
        line_dash="dash",
        annotation_text="League average",
    )
    st.plotly_chart(fig, width="stretch")

    fig2 = px.scatter(
        df,
        x="payroll_millions",
        y="total_production",
        text="team",
        title=f"Team Payroll vs. Total {unit.title()}s",
        labels={
            "payroll_millions": "Payroll ($ millions)",
            "total_production": f"Season total {unit}s",
        },
    )
    fig2.update_traces(textposition="top center")
    st.plotly_chart(fig2, width="stretch")

    st.dataframe(
        df.rename(columns={
            "rank": "Rank",
            "team": "Team",
            "players": "Players",
            "payroll_millions": "Payroll ($M)",
            "total_production": f"Total {unit}s",
            "cost_per_unit": f"$ per {unit}",
        }),
        width="stretch",
        hide_index=True,
    )

    if body.get("excluded_players"):
        st.caption(
            f"{body['excluded_players']} players traded mid-season "
            "(listed as 2TM/3TM) are left out because their salary and "
            "stats cannot be split between teams."
        )
