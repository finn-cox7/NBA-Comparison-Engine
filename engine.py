import pandas as pd
from hashtable import HashTable

FEATURES = ["pts", "reb", "ast", "stl", "blk",
            "rim", "paint", "mid", "corner3", "atb3"]

def load_players(path="data/players_clean.csv"):
    df = pd.read_csv(path)
    df = df[df["season"] >= 2000].reset_index(drop=True)
    return df

def scale_features(df):
    scaled = df.copy()
    for col in FEATURES:
        lo, hi = df[col].min(), df[col].max()
        scaled[col] = (df[col] - lo) / (hi - lo)
    return scaled

def build_table(scaled):
    table = HashTable()
    for n, (_, row) in enumerate(scaled.iterrows()):
        vector = tuple(float(row[c]) for c in FEATURES)
        table.insert(row["key"], vector)
    return table

df = load_players()
scaled = scale_features(df)
table = build_table(scaled)
k = df.loc[0, "key"]