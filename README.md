# DS3500-Final-Project

# NBA Salary vs. Performance Analyzer

DS3500 Final Project — Interactive Visualization Track

## Project Description

An interactive NBA analytics dashboard that compares player salaries and performance during the 2024–2025 season. Users can explore salary vs. performance statistics and compare players based on their estimated value.

The project uses Streamlit for the dashboard, FastAPI for the backend, SQLite for storing player data, and Plotly for interactive visualizations.

## How to Run

### 1. Clone the Repository

```bash
git clone https://github.com/saahirbeotra/DS3500-Final-Project.git
cd DS3500-Final-Project
```

### 2. Create and Activate a Virtual Environment

```bash
python -m venv .venv
source .venv/bin/activate
```

For Windows, use `.venv\Scripts\activate` instead.

### 3. Install Dependencies

```bash
python -m pip install -r requirements.txt
```

### 4. Start FastAPI

In the first terminal:

```bash
python -m uvicorn main:app --reload
```

FastAPI: http://127.0.0.1:8000

Swagger API documentation: http://127.0.0.1:8000/docs

### 5. Start Streamlit

Open a second terminal in the project folder:

```bash
python -m streamlit run app.py
```

Streamlit dashboard: http://localhost:8501

Keep both terminals running.

### 6. Upload the Dataset

When running the project for the first time:

1. Open the Streamlit dashboard.
2. Upload `data/nba_players_2024_25_combined.csv` using the sidebar.
3. Click **Save to database**.
4. Select a visualization to explore.

The data is stored in SQLite and remains available after refreshing or restarting the app.

## Running Tests

```bash
python -m pytest tests -v
```
