import os, kagglehub, pandas as pd

path = kagglehub.dataset_download("sumitrodatta/nba-aba-baa-stats")
shoot = pd.read_csv(os.path.join(path, "Player Shooting.csv"))
per36 = pd.read_csv(os.path.join(path, "Per 36 Minutes.csv"))
shoot, per36 = shoot[shoot["lg"] == "NBA"], per36[per36["lg"] == "NBA"]

df = shoot.merge(per36, on=["season", "player_id", "team"], suffixes=("", "_p36"))
df = df.sort_values("mp", ascending=False).drop_duplicates(["player_id", "season"])
df = df[(df["season"] < 2027) & (df["mp"] >= 500)]

three = df["percent_fga_from_x3p_range"]
corner = (three * df["percent_corner_3s_of_3pa"]).where(three > 0, 0.0)

out = pd.DataFrame({
    "key": df["player_id"] + "_" + df["season"].astype(str),
    "player": df["player"], "season": df["season"], "team": df["team"],
    "pts": df["pts_per_36_min"], "reb": df["trb_per_36_min"],
    "ast": df["ast_per_36_min"], "stl": df["stl_per_36_min"],
    "blk": df["blk_per_36_min"],
    "rim": df["percent_fga_from_x0_3_range"],
    "paint": df["percent_fga_from_x3_10_range"],
    "mid": df["percent_fga_from_x10_16_range"] + df["percent_fga_from_x16_3p_range"],
    "corner3": corner, "atb3": three - corner,
}).dropna()

os.makedirs("data", exist_ok=True)
out.to_csv("data/players_clean.csv", index=False)

zones = ["rim", "paint", "mid", "corner3", "atb3"]
print(len(out), out["season"].min(), out["season"].max())
print("duplicate keys:", out["key"].duplicated().sum())
print(out[zones].sum(axis=1).describe())