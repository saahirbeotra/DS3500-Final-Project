import pandas as pd
import plotly.express as px
import streamlit as st
import requests

from fastapi import APIRouter, HTTPException, Query

router = APIRouter()


def setup_feature(storage, cache):

    @router.get("/analysis/salary-performance")
    def salary_performance(
        metric: str = Query(default="ppg"),
        min_games: int = Query(default=20, ge=0, le=82),
    ):
        if metric not in ("ppg", "apg", "rpg"):
            raise HTTPException(
                status_code=400,
                detail="Metric must be ppg, apg, or rpg"
            )

        key = f"salary-performance:{metric}:{min_games}"
        cached = cache.get(key)

        if cached is not None:
            return cached

        rows = storage.get_players(min_games)

        data = [
            {
                "player": row["player"],
                "team": row["team"],
                "salary_millions": round(
                    row["salary"] / 1_000_000, 3
                ),
                "performance": row[metric],
                "games": row["games"],
            }
            for row in rows
        ]

        result = {
            "metric": metric,
            "data": data,
            "total_rows": len(data),
        }

        cache.set(key, result, ttl=90)
        return result


def show_feature(api_url):
    st.header("Salary vs. Performance")

    metric = st.selectbox(
        "Performance stat",
        ["ppg", "apg", "rpg"],
        format_func=lambda x: {
            "ppg": "Points per game",
            "apg": "Assists per game",
            "rpg": "Rebounds per game",
        }[x],
    )

    min_games = st.slider(
        "Minimum games played", 0, 82, 20
    )

    try:
        response = requests.get(
            api_url + "/analysis/salary-performance",
            params={
                "metric": metric,
                "min_games": min_games,
            },
            timeout=10,
        )
        response.raise_for_status()

        data = response.json()["data"]

        if not data:
            st.warning(
                "No players found. Upload a CSV using the sidebar."
            )
            return

        df = pd.DataFrame(data)

        fig = px.scatter(
            df,
            x="salary_millions",
            y="performance",
            hover_name="player",
            color="team",
            labels={
                "salary_millions": "Salary ($ millions)",
                "performance": metric.upper(),
            },
            title="Salary vs. Player Production",
        )

        st.plotly_chart(fig, use_container_width=True)

        st.dataframe(
            df.sort_values("performance", ascending=False),
            use_container_width=True,
            hide_index=True,
        )

    except requests.RequestException:
        st.error(
            "Cannot reach FastAPI. "
            "Start the server with: "
            "python -m uvicorn main:app --reload"
        )