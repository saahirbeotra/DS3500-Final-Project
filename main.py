import io
import logging

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from src.cache import SimpleCache
from src.cleaning import clean_players
from src.database import PlayerStorage

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

app = FastAPI(title="NBA Salary vs Performance API")
storage = PlayerStorage()
cache = SimpleCache()


@app.get("/health")
def health():
    return {"status": "ok"}


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    if not (file.filename or "").lower().endswith(".csv"):
        raise HTTPException(status_code=400, detail="Please upload a CSV file")
    try:
        df = pd.read_csv(io.BytesIO(await file.read()))
        df = clean_players(df)
    except (ValueError, pd.errors.ParserError, pd.errors.EmptyDataError, UnicodeDecodeError) as error:
        raise HTTPException(status_code=400, detail=str(error)) from error
    storage.replace_players(df)
    cache.invalidate()
    logger.info("Uploaded %s players; cache cleared", len(df))
    return {"rows": len(df), "message": "Players saved to SQLite"}


@app.get("/players")
def list_players(min_games: int = Query(default=0, ge=0, le=82)):
    return {"data": storage.get_players(min_games), "total_rows": storage.count()}


@app.get("/analysis/salary-performance")
def salary_performance(
    metric: str = Query(default="ppg"),
    min_games: int = Query(default=20, ge=0, le=82),
):
    if metric not in ("ppg", "apg", "rpg"):
        raise HTTPException(status_code=400, detail="Metric must be ppg, apg, or rpg")
    key = f"salary-performance:{metric}:{min_games}"
    cached = cache.get(key)
    if cached is not None:
        logger.info("Cache HIT: %s", key)
        return cached
    logger.info("Cache MISS: %s", key)
    rows = storage.get_players(min_games)
    data = [
        {"player": row["player"], "team": row["team"],
         "salary_millions": round(row["salary"] / 1_000_000, 3),
         "performance": row[metric], "games": row["games"]}
        for row in rows
    ]
    result = {"metric": metric, "data": data, "total_rows": len(data)}
    cache.set(key, result, ttl=90)
    return result
