import sqlite3
from pathlib import Path


class PlayerStorage:
    def __init__(self, path="data/players.db"):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.connect() as connection:
            connection.execute("""
                CREATE TABLE IF NOT EXISTS players (
                    player TEXT PRIMARY KEY,
                    team TEXT NOT NULL,
                    salary REAL NOT NULL,
                    ppg REAL NOT NULL,
                    apg REAL NOT NULL,
                    rpg REAL NOT NULL,
                    games INTEGER NOT NULL
                )
            """)

    def connect(self):
        connection = sqlite3.connect(self.path)
        connection.row_factory = sqlite3.Row
        return connection

    def replace_players(self, df):
        rows = list(df[["player", "team", "salary", "ppg", "apg", "rpg", "games"]].itertuples(index=False, name=None))
        with self.connect() as connection:
            connection.execute("DELETE FROM players")
            connection.executemany(
                "INSERT INTO players (player, team, salary, ppg, apg, rpg, games) VALUES (?, ?, ?, ?, ?, ?, ?)",
                rows,
            )

    def get_players(self, min_games=0):
        with self.connect() as connection:
            rows = connection.execute(
                "SELECT player, team, salary, ppg, apg, rpg, games FROM players WHERE games >= ? ORDER BY player",
                (min_games,),
            ).fetchall()
        return [dict(row) for row in rows]

    def count(self):
        with self.connect() as connection:
            return connection.execute("SELECT COUNT(*) FROM players").fetchone()[0]
