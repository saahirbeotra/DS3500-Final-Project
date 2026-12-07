import io
import logging

import pandas as pd
from fastapi import FastAPI, File, HTTPException, Query, UploadFile

from src.cache import SimpleCache
from src.cleaning import clean_players
from src.database import PlayerStorage

from features.saahir import router, setup_feature
from features.ian import router as ian_router
from features.ian import setup_feature as ian_setup_feature
from features.ryan import router as ryan_router
from features.ryan import setup_feature as ryan_setup_feature
from features.muad import router as muad_router
from features.muad import setup_feature as muad_setup_feature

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
        raise HTTPException(
            status_code=400,
            detail="Please upload a CSV file"
        )

    try:
        df = pd.read_csv(io.BytesIO(await file.read()))
        df = clean_players(df)

    except (
        ValueError,
        pd.errors.ParserError,
        pd.errors.EmptyDataError,
        UnicodeDecodeError
    ) as error:
        raise HTTPException(
            status_code=400,
            detail=str(error)
        ) from error

    storage.replace_players(df)
    cache.invalidate()

    logger.info("Uploaded %s players; cache cleared", len(df))

    return {
        "rows": len(df),
        "message": "Players saved to SQLite"
    }


@app.get("/players")
def list_players(min_games: int = Query(default=0, ge=0, le=82)):
    return {
        "data": storage.get_players(min_games),
        "total_rows": storage.count()
    }


setup_feature(storage, cache)
app.include_router(router)

ian_setup_feature(storage, cache)
app.include_router(ian_router)

ryan_setup_feature(storage, cache)
app.include_router(ryan_router)

muad_setup_feature(storage, cache)
app.include_router(muad_router)
