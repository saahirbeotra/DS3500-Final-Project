"""
NBA Player Best Value Index feature by Ian.
Uses multiple linear regression to estimate player salaries
and compare estimated salaries with actual salaries.
"""
import pandas as pd
import plotly.express as px
import requests
import streamlit as st
from sklearn.linear_model import LinearRegression
from fastapi import APIRouter, HTTPException, Query

router = APIRouter()

def calculate_value(rows):
    df = pd.DataFrame(rows)

    if df.empty:
        return df

    df = df[df["salary"] > 0].copy()

    if df.empty:
        return df

    X = df[["ppg", "apg", "rpg", "games"]]
    y = df["salary"]

    model = LinearRegression()
    model.fit(X, y)

    df["estimated_value"] = model.predict(X)

    df = df[df["estimated_value"] > 0].copy()

    df["value_index"] = df["estimated_value"] / df["salary"]

    df["salary_millions"] = df["salary"] / 1000000
    df["value_millions"] = df["estimated_value"] / 1000000

    return df


def show_value_index(API):
    st.header("NBA Player Best Value Index")

    st.write(
        "Compare a player's estimated value to their actual salary "
        "using multiple linear regression."
    )

    min_games = st.slider("Minimum games played", 0, 82, 20)

    limit = st.slider("Number of players", 5, 50, 10)

    ranking = st.selectbox(
        "Ranking",
        ["Best Value", "Worst Value"]
    )

    try:
        response = requests.get(
            API + "/analysis/value-index",
            params={
                "min_games": min_games,
                "limit": limit,
                "ranking": ranking
            },
            timeout=10
        )

        response.raise_for_status()

        data = response.json()["data"]

        if not data:
            st.warning("No players found.")
            return

        df = pd.DataFrame(data)

        fig = px.bar(
            df,
            x="player",
            y="value_index",
            color="team",
            title="NBA Player Value Rankings",
            labels={
                "player": "Player",
                "value_index": "Value Index"
            }
        )
        fig.add_hline(y=1)

        st.plotly_chart(fig, use_container_width=True)

        fig2 = px.scatter(
            df,
            x="salary_millions",
            y="value_millions",
            hover_name="player",
            color="team",
            title="Actual Salary vs Estimated Value",
            labels={
                "salary_millions": "Actual Salary ($M)",
                "value_millions": "Estimated Value ($M)"
            }
        )

        st.plotly_chart(fig2, use_container_width=True)

        st.dataframe(
            df[[
                "player",
                "team",
                "ppg",
                "apg",
                "rpg",
                "games",
                "salary_millions",
                "value_millions",
                "value_index"
            ]],
            use_container_width=True,
            hide_index=True
        )

        st.caption(
            "A value index above 1 indicates potential undervaluation. "
            "A value index below 1 indicates potential overvaluation."
        )

    except requests.RequestException:
        st.error("Unable to retrieve player value data.")

def setup_feature(storage, cache):

    @router.get("/analysis/value-index")
    def value_index(
        min_games: int = Query(default=20, ge=0, le=82),
        limit: int = Query(default=10, ge=5, le=50),
        ranking: str = Query(default="Best Value")
    ):
        if ranking not in ("Best Value", "Worst Value"):
            raise HTTPException(
                status_code=400,
                detail="Invalid ranking"
            )
        key = f"value-index:{min_games}:{limit}:{ranking}"

        cached = cache.get(key)

        if cached is not None:
            return cached

        rows = storage.get_players(0)

        if len(rows) < 5:
            return {"data": [], "total_rows": 0}
        df = calculate_value(rows)
        if df.empty:
            return {"data": [], "total_rows": 0}
        df = df[df["games"] >= min_games]
        if ranking == "Best Value":
            df = df.sort_values("value_index", ascending=False)
        else:
            df = df.sort_values("value_index", ascending=True)

        df = df.head(limit)

        result = {
            "data": df.to_dict(orient="records"),
            "total_rows": len(df)
        }
        cache.set(key, result, ttl=90)
        return result