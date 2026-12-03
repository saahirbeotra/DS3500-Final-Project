import pandas as pd
from io import StringIO

def read_nba_csv(filepath, skiprows=0):
    with open(filepath, "r", encoding="utf-8-sig") as file:
        lines = file.readlines()

    cleaned_lines = [
        line.strip().removeprefix('"').removesuffix('"')
        for line in lines
    ]

    csv_text = "\n".join(cleaned_lines)
    return pd.read_csv(StringIO(csv_text), skiprows=skiprows)


stats = read_nba_csv("data/NBA Player Statistics 2024-2025.csv")

salaries = read_nba_csv(
    "data/NBA Salaries 2024-2025.csv",
    skiprows=1
)

# Match players using their Basketball Reference IDs
stats = stats.rename(columns={
    "Player-additional": "player_id",
    "Player": "player",
    "Team": "team",
    "PTS": "ppg",
    "AST": "apg",
    "TRB": "rpg",
    "G": "games",
})

salaries = salaries.rename(columns={
    "-9999": "player_id",
    "2024-25": "salary",
})

# Convert salaries like $55,761,216 into numbers
salaries["salary"] = (
    salaries["salary"]
    .astype(str)
    .str.replace("$", "", regex=False)
    .str.replace(",", "", regex=False)
)

salaries["salary"] = pd.to_numeric(
    salaries["salary"], errors="coerce"
)

# Select one season-level statistics row per player
stats = stats.sort_values("games", ascending=False)
stats = stats.drop_duplicates(subset="player_id")

# Join salary data with player statistics
combined = stats.merge(
    salaries[["player_id", "salary"]],
    on="player_id",
    how="inner"
)

# Keep only the columns our app expects
combined = combined[
    ["player", "team", "salary", "ppg", "apg", "rpg", "games"]
]

# Save the final dataset
combined.to_csv("data/nba_players_2024_25.csv", index=False)

print(f"Successfully combined {len(combined)} NBA players!")
print(combined.head())