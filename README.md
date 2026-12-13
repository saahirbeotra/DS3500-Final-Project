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
source .venv/bin/activate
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
## Individual Contributions

### Saahir — Salary vs. Performance

- Implemented an interactive visualization comparing NBA player salaries with points, assists, and rebounds per game.
- Added performance metric and minimum games played filters.
- Implemented the `/analysis/salary-performance` API endpoint.
- Wrote automated tests for salary-performance analysis, filtering, and caching.

### Ian — NBA Player Best Value Index

- Implemented a multiple linear regression model to estimate player salaries using points, assists, rebounds, and games played.
- Calculated a value index by dividing estimated salary by actual salary.
- Added best and worst value rankings, interactive charts, and filtering options.
- Implemented the `/analysis/value-index` API endpoint.
- Wrote six automated tests covering value index calculations, best and worst rankings, minimum games filtering, invalid ranking handling, and cache invalidation.

### Ryan — Team Payroll Efficiency

- Implemented an analysis comparing team payroll with total season production.
- Added interactive visualizations for the cost per point, assist, or rebound.
- Implemented the `/analysis/team-payroll` API endpoint.
- Wrote automated tests for team payroll calculations, filtering, validation, and caching.

### Muad — Player Comps

- Implemented a player comparison feature using standardized performance statistics to identify similar players.
- Added interactive visualizations comparing player performance and salaries.
- Implemented the `/analysis/player-comps` API endpoint.
- Wrote automated tests for player comparisons and invalid player handling.

## Caching

The application uses an in-memory cache to store API analysis results and avoid repeating calculations for identical requests.

Each feature uses a cache key containing the request parameters that affect its results:

| Feature | Cache Key Parameters |
|---|---|
| Salary vs. Performance | Metric, minimum games |
| NBA Player Best Value Index | Minimum games, player limit, ranking |
| Team Payroll Efficiency | Metric, minimum games |
| Player Comps | Player name, number of comparisons, minimum games |

Cached responses expire after 90 seconds. When a new CSV dataset is successfully uploaded, the application invalidates all cached results to ensure subsequent requests use the updated SQLite data.
