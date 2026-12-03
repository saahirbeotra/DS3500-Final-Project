import pandas as pd
import plotly.express as px
import requests
import streamlit as st

API = "http://127.0.0.1:8000"

st.title("NBA Salary vs. Performance Analyzer")
st.caption("DS3500 Final Project — Visualization track")

st.sidebar.header("Navigation")
page = st.sidebar.radio("Choose a feature", [
    "Salary vs. Performance (Saahir)",
    "Teammate Feature 2",
    "Teammate Feature 3",
    "Teammate Feature 4",
])

st.sidebar.header("Data")
st.sidebar.info("The included CSV is fictional demo data. Replace it with real NBA salary and stats data before presenting.")
uploaded_file = st.sidebar.file_uploader("Upload cleaned player CSV", type=["csv"])
if uploaded_file and st.sidebar.button("Save to database"):
    try:
        response = requests.post(API + "/upload", files={"file": (uploaded_file.name, uploaded_file.getvalue(), "text/csv")}, timeout=15)
        response.raise_for_status()
        st.sidebar.success(f"Saved {response.json()['rows']} players")
    except requests.RequestException as error:
        st.sidebar.error(f"Upload failed: {error}")

if page == "Salary vs. Performance (Saahir)":
    st.header("Salary vs. Performance")
    metric = st.selectbox("Performance stat", ["ppg", "apg", "rpg"], format_func=lambda x: {"ppg": "Points per game", "apg": "Assists per game", "rpg": "Rebounds per game"}[x])
    min_games = st.slider("Minimum games played", 0, 82, 20)
    try:
        response = requests.get(API + "/analysis/salary-performance", params={"metric": metric, "min_games": min_games}, timeout=10)
        response.raise_for_status()
        data = response.json()["data"]
        if not data:
            st.warning("No players found. Upload a CSV using the sidebar.")
        else:
            df = pd.DataFrame(data)
            fig = px.scatter(df, x="salary_millions", y="performance", hover_name="player", color="team",
                             labels={"salary_millions": "Salary ($ millions)", "performance": metric.upper()},
                             title="Salary vs. Player Production")
            st.plotly_chart(fig, use_container_width=True)
            st.dataframe(df.sort_values("performance", ascending=False), use_container_width=True, hide_index=True)
    except requests.RequestException:
        st.error("Cannot reach FastAPI. Start the server with: python -m uvicorn main:app --reload")
elif page == "Teammate Feature 2":
    st.info("Reserved for teammate 2. Add their feature to features/feature_2.py.")
elif page == "Teammate Feature 3":
    st.info("Reserved for teammate 3. Add their feature to features/feature_3.py.")
else:
    st.info("Reserved for teammate 4. Add their feature to features/feature_4.py.")
