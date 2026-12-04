import requests
import streamlit as st

from features.saahir import show_feature
from features.ian import show_value_index
from features.ryan import show_team_payroll

API = "http://127.0.0.1:8000"

st.title("NBA Salary vs. Performance Analyzer")
st.caption("DS3500 Final Project — Visualization track")

st.sidebar.header("Navigation")

page = st.sidebar.radio(
    "Choose a feature",
    [
        "Salary vs. Performance (Saahir)",
        "NBA Player Best Value Index (Ian)",
        "Team Payroll Efficiency (Ryan)",
        "Teammate Feature 4",
    ],
)

st.sidebar.header("Data")

uploaded_file = st.sidebar.file_uploader(
    "Upload cleaned player CSV",
    type=["csv"],
)

if uploaded_file and st.sidebar.button("Save to database"):
    try:
        response = requests.post(
            API + "/upload",
            files={
                "file": (
                    uploaded_file.name,
                    uploaded_file.getvalue(),
                    "text/csv",
                )
            },
            timeout=15,
        )
        response.raise_for_status()
        st.sidebar.success(
            f"Saved {response.json()['rows']} players"
        )
    except requests.RequestException as error:
        st.sidebar.error(f"Upload failed: {error}")


if page == "Salary vs. Performance (Saahir)":
    show_feature(API)

elif page == "NBA Player Best Value Index (Ian)":
    show_value_index(API)

elif page == "Team Payroll Efficiency (Ryan)":
    show_team_payroll(API)

elif page == "Teammate Feature 4":
    st.info("Reserved for teammate 4. Add their feature to features/feature_4.py.")
