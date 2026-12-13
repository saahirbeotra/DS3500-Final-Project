import pandas as pd

COLUMNS = ["player", "team", "salary", "ppg", "apg", "rpg", "games"]


def clean_players(df):
    missing = [name for name in COLUMNS if name not in df.columns]
    if missing:
        raise ValueError("Missing columns: " + ", ".join(missing))

    df = df[COLUMNS].copy()
    df["player"] = df["player"].astype("string").str.strip()
    df["team"] = df["team"].astype("string").str.strip()
    for column in ["salary", "ppg", "apg", "rpg", "games"]:
        df[column] = pd.to_numeric(df[column], errors="coerce")

    df = df.dropna(subset=COLUMNS).drop_duplicates(subset=["player"])
    df = df[(df["player"] != "") & (df["team"] != "")]
    df = df[(df["salary"] > 0) & (df["games"] >= 0) & (df["games"] <= 82)]
    df = df[(df["ppg"] >= 0) &(df["apg"] >= 0) &(df["rpg"] >= 0)]
    if df.empty:
        raise ValueError("No valid player rows found")
    return df
