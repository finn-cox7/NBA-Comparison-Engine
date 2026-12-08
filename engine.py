"""NBA player similarity engine.

Design decisions
  1. The target player is excluded from their own results: every season of
     that player, not just the one searched. (--include-own-seasons turns
     this off and only excludes the exact player-season.)
  2. If K is larger than the number of other players, all of them are returned.
  3. Pool: player-seasons from 2000 on (season = ending year, so 2003 = 2002-03).
  4. A player is picked by name and season.

Usage (from the project root, where data/ lives):
    python3 engine.py "Allen Iverson" 2003
    python3 engine.py "Stephen Curry" 2016 -k 10
"""
import argparse
import difflib
import heapq
import math

import pandas as pd

from hashtable import HashTable

FEATURES = ["pts", "reb", "ast", "stl", "blk",
            "rim", "paint", "mid", "corner3", "atb3"]
MIN_SEASON = 2000


# ---------------------------------------------------------------- loading

def load_players(path="data/players_clean.csv"):
    df = pd.read_csv(path)
    return df[df["season"] >= MIN_SEASON].reset_index(drop=True)


def scale_features(df):
    """Min-max scale every feature to 0..1, using only the rows in df."""
    scaled = df.copy()
    for col in FEATURES:
        lo, hi = df[col].min(), df[col].max()
        scaled[col] = 0.0 if hi == lo else (df[col] - lo) / (hi - lo)
    return scaled


def build_vectors(scaled):
    """List of (key, vector) pairs; each vector is a tuple of 10 floats."""
    rows = scaled[FEATURES].itertuples(index=False, name=None)
    return [(key, tuple(float(v) for v in row))
            for key, row in zip(scaled["key"], rows)]


def build_table(vectors):
    """Custom HashTable: key -> vector."""
    table = HashTable()
    for key, vec in vectors:
        table.insert(key, vec)
    return table


def build_name_index(df):
    """(lowercase name, season) -> key, so the CLI can find a player."""
    return {(p.lower(), int(s)): k
            for p, s, k in zip(df["player"], df["season"], df["key"])}


def build_info(df):
    """key -> (name, season, team), for printing results."""
    return {k: (p, int(s), t)
            for k, p, s, t in zip(df["key"], df["player"],
                                  df["season"], df["team"])}


# ------------------------------------------------------------- similarity

def euclidean(a, b):
    return math.sqrt(sum((x - y) ** 2 for x, y in zip(a, b)))


def top_k_heap(target_vec, candidates, k, exclude_key=None):
    """The k nearest candidates to target_vec, as (distance, key) pairs,
    closest first. Runs in O(N log K) using a max-heap of size k.

    heapq is a min-heap, so distances are stored negated: the root is then
    the WORST (largest-distance) match kept so far, which is the one to evict.
    """
    if k <= 0:
        return []
    heap = []  # entries are (-distance, key)
    for key, vec in candidates:
        if key == exclude_key:
            continue
        d = euclidean(target_vec, vec)
        if len(heap) < k:
            heapq.heappush(heap, (-d, key))
        elif d < -heap[0][0]:               # better than the current worst
            heapq.heapreplace(heap, (-d, key))
    return sorted((-neg_d, key) for neg_d, key in heap)


def top_k_sorted(target_vec, candidates, k, exclude_key=None):
    """Reference version: compute every distance, sort all, take k.
    O(N log N). Used by the tests and the benchmark."""
    scored = [(euclidean(target_vec, vec), key)
              for key, vec in candidates if key != exclude_key]
    scored.sort()
    return scored[:max(k, 0)]


def player_id(key):
    """'iversal01_2003' -> 'iversal01'"""
    return key.rsplit("_", 1)[0]


def find_similar(table, vectors, key, k, include_own_seasons=False):
    target_vec = table.get(key)
    if include_own_seasons:
        return top_k_heap(target_vec, vectors, k, exclude_key=key)
    pid = player_id(key)
    others = [(other, vec) for other, vec in vectors if player_id(other) != pid]
    return top_k_heap(target_vec, others, k)
# -------------------------------------------------------------------- CLI

def missing_message(df, name, season):
    rows = df[df["player"].str.lower() == name.lower()]
    if rows.empty:
        close = difflib.get_close_matches(name, df["player"].unique(), n=3)
        msg = f"No player named '{name}' found."
        if close:
            msg += " Did you mean: " + ", ".join(close) + "?"
        return msg
    seasons = ", ".join(str(s) for s in sorted(rows["season"]))
    return (f"No {season} season for {rows['player'].iloc[0]} "
            f"(seasons in the data: {seasons}).")


def main():
    parser = argparse.ArgumentParser(
        description="Find the players whose play style is closest to a "
                    "given player-season.")
    parser.add_argument("name", help='player name, e.g. "Allen Iverson"')
    parser.add_argument("season", type=int,
                        help="season ending year (2003 means 2002-03)")
    parser.add_argument("-k", type=int, default=5,
                        help="how many similar players to show (default 5)")
    parser.add_argument("--include-own-seasons", action="store_true",
                        help="also allow the same player's other seasons")
    args = parser.parse_args()

    df = load_players()
    scaled = scale_features(df)
    vectors = build_vectors(scaled)
    table = build_table(vectors)
    name_index = build_name_index(df)
    info = build_info(df)

    key = name_index.get((args.name.lower(), args.season))
    if key is None:
        print(missing_message(df, args.name, args.season))
        return 1

    name, season, team = info[key]
    results = find_similar(table, vectors, key, args.k,
                           include_own_seasons=args.include_own_seasons)
    print(f"Closest to {name}, {season} ({team}):")
    for rank, (dist, other) in enumerate(results, start=1):
        n, s, t = info[other]
        print(f"{rank:>3}. {n:<26} {s}  {t:<4} distance {dist:.3f}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())