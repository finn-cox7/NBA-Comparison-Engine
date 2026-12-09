# Basketball Player Similarity & Shot Profile Engine

CSE 20312 Data Structures, Final Project. Finn Cox.

Pick any NBA player-season from 2000 to 2026 and get the K player-seasons with the most similar style of play. "Style" is a 10-number profile: five per-36-minute box-score stats and five shot-selection shares. The project includes a command-line tool, a small web interface, a hash table I built from scratch, unit tests, and benchmarks.

- Demo video: https://notredame.hosted.panopto.com/Panopto/Pages/Viewer.aspx?id=1e7b8a2c-2356-4a0f-9f37-b51b00154642 

## 1. Why this project

I follow the NBA pretty closely and knew there was a lot of easily accessible data. A lot of pundits talk all about 'player archetypes' and I wanted to see if I could find a way to show them using statistics and algorithms

## 2. Quick start

Requirements: Python 3.9+ and these packages.

```
python3 -m pip install pandas flask matplotlib kagglehub
```

`flask` is only for the web interface, `matplotlib` only for the benchmark plot, and `kagglehub` only to rebuild the data. The cleaned data (`data/players_clean.csv`) is included, so none of the data steps are needed to run the project.

Run everything from the project root.

```
# Command line
python3 engine.py "Allen Iverson" 2003
python3 engine.py "Stephen Curry" 2016 -k 10
python3 engine.py "Allen Iverson" 2003 --include-own-seasons

# Web interface, then open http://127.0.0.1:8000
python3 gui.py

# Tests
python3 -m unittest hashtable_test -v
python3 -m unittest test_engine -v

# Benchmarks (takes a few seconds; writes benchmark_lookup.png)
python3 benchmark.py

# Rebuild the data from scratch (downloads the dataset on first run)
python3 data_ingestion/clean_data.py
```

A season is named by the year it ends, so 2003 means the 2002-03 season.

Example output:

```
python3 engine.py "Allen Iverson" 2003
```

### Files

| File | What it is |
|---|---|
| `hashtable.py` | My hash table (the bootstrap subproject) |
| `hashtable_test.py` | Unit tests for the hash table |
| `engine.py` | Loading, scaling, distance, top-K search, and the command-line tool |
| `engine_test.py` | Unit tests for the engine |
| `benchmark.py` | Lookup and top-K performance measurements |
| `gui.py` | Local web interface |
| `data/players_clean.csv` | The cleaned dataset |
| `data_ingestion/` | builds the dataset |
| `plan.md` | The project plan |

## 3. Data

**Source:** Basketball-Reference statistics, through the Kaggle dataset "NBA Stats (1947-present)" by sumitrodatta (`sumitrodatta/nba-aba-baa-stats`). I first tried NBA.com's stats endpoints through the `nba_api` package, but the requests kept timing out, so I switched to this dataset.

**Files used:** `Player Shooting.csv` (share of shots by distance) and `Per 36 Minutes.csv` (box-score stats per 36 minutes).

**Cleaning** (`data_ingestion/clean_data.py`):

1. Keep NBA rows only (the dataset also holds ABA and BAA seasons).
2. Join the two files on season, player, and team.
3. A traded player has one row per team plus a combined row. Keep one row per player per season: the one with the most minutes, which is the combined row.
4. Drop the 2027 season, which is still being played, and keep only players with at least 500 total minutes in a season. Per-36 numbers from a few minutes of play are too noisy.
5. Drop rows with missing values. One exception: a player who took no three-pointers has no "corner share", so it is set to 0.

The cleaned file starts in 1997, the first season with shot-distance data. The engine uses the 2000 season onward, which gives **9,248 player-seasons from 2000 to 2026**.

## 4. The 10 features

**Box score, per 36 minutes:** points, rebounds, assists, steals, blocks. Per-36 numbers put a starter and a bench player on the same footing. Season totals would mostly measure playing time.

**Shot selection, as shares of field-goal attempts** (the five shares add up to about 1):

*| Feature | Meaning |*
| rim | Shots from 0 to 3 feet |
| paint | Shots from 3 to 10 feet |
| mid | Shots from 10 feet out to the three-point line |
| corner3 | Three-point share times the corner share of three-point attempts |
| atb3 | Above-the-break threes: three-point share minus corner3 |

Basketball-Reference gives distance bands, not the zone names NBA.com uses, so these five are built from the bands, as shown above.
## 5. How the engine works

1. **Load and scale.** Each of the 10 features is min-max scaled to the range 0 to 1: `(x - min) / (max - min)`. Without scaling, points per 36 (up to the 30s) would drown out the shot shares (always between 0 and 1). Scaling uses only the seasons being searched.
2. **Store.** Every player-season goes into my hash table, keyed by an ID like `iversal01_2003` (Basketball-Reference player ID plus season), with its scaled 10-number tuple as the value.
3. **Look up the target.** The user gives a name and a season. A dictionary maps `(name, season)` to the key, and the hash table returns that player's vector.
4. **Distance.** Euclidean distance between two scaled vectors: the square root of the sum of squared differences. Smaller means more similar.
5. **Top-K with a heap.** I scan all candidates and keep the K closest in a heap of size K. Python's `heapq` is a min-heap, so I store each distance negated. That puts the worst match kept so far at the root. A new candidate that beats the root replaces it, and otherwise it is skipped. At the end the K entries are sorted, closest first.
6. **Exclusions.** The target is never in its own results. By default every season of the target player is excluded, since a player's closest match is usually the same player a year earlier or later. `--include-own-seasons` turns that off and removes only the exact season searched. If K is bigger than the number of candidates, every candidate is returned.

**Complexity.** The scan computes N distances, which is O(N) either way. Keeping the top K with a size-K heap costs O(N log K) comparisons. Sorting every distance costs O(N log N). `heapq` is the standard-library heap. It is not something I built.

## 6. The hash table (bootstrap subproject)

`hashtable.py` is an extension of my homework 6 hash table, written in C, rebuilt in Python.

**Design.** Open addressing with linear probing. Two parallel lists hold the keys and the values, and a special `_EMPTY` marker means an unused slot. The hash function is djb2: start at 5381, then for each character set `h = h * 33 + ord(character)`, keeping the result within 64 bits to match what the C version does when it overflows. The slot is the hash modulo the current capacity. A lookup walks forward from that slot, wrapping around, until it finds the key or an empty slot. An empty slot means the key was never inserted.

**Resizing.** The table starts with 10 slots. After each insert of a new key, if the number of keys divided by the capacity exceeds 0.75, the capacity doubles. Every key must be re-inserted into the new table, because a key's slot depends on the capacity. Copying entries to the same index would break every lookup.

**What follows from that:**

- The load factor never stays above 0.75, so there is always at least one empty slot. That guarantees a probe loop ends.
- Right after a doubling the load is just over 0.375, and it climbs back to 0.75 before the next one.
- With load at most 0.75, the expected cost of a successful search is about 2.5 probes, and an unsuccessful one about 8.5 (the standard linear-probing estimates, `1/2 * (1 + 1/(1 - load))` and `1/2 * (1 + 1/(1 - load)^2)`).
- A single insert that triggers a resize costs O(N), but doubling spreads that out so inserts are O(1) on average.
- Looking up a missing key raises `KeyError`. Overwriting an existing key replaces its value without changing the size. I did not implement deletion, because the project never removes entries.

**What carried over from HW06 and what is new:**

*| HW06 (C) | Python version |*
| `table_create` | `__init__` (capacity only; the 0.75 threshold is fixed in the code, where HW06 took it as a parameter) |
| `djb_hash`, provided with the homework | `hash_function`, ported to Python |
| `table_locate` | `locate` |
| `table_insert`, `table_resize` | `insert`, `_resize` |
| `table_lookup` (returned -1 when missing) | `get` (raises `KeyError`) |
| `table_delete`, `table_print` | Not needed |

New in this project: the values are 10-number vectors instead of `long`s, it runs on real NBA data, and it is measured against `dict` and a pandas DataFrame (section 8).

**Library structures used elsewhere:** the engine uses pandas to load and scale data and `heapq` for the heap. In the benchmark, `dict` and pandas are the comparison points for my table.

## 7. Testing

Both test files use Python's `unittest`.

**`hashtable_test.py` (6 tests):** the hash function is repeatable; `hash_function("ab")` equals 5,863,208, a value I worked out by hand; insert then `get` returns the value; a missing key raises `KeyError`; overwriting a key changes the value but not the size; and the table grows when it fills up, with every key still retrievable.

**`test_engine.py` (5 tests):**

*| Test | What it checks |*
| `test_scaled_values` | Min-max scaling gives 0 for the smallest value, 1 for the largest, and nothing outside 0 to 1 |
| `test_distance_to_self` | A vector's distance to itself is exactly 0 |
| `test_heap_result_matches_sorted` | The heap search returns the same distances as a slow reference that sorts everything, for K = 1, 3, 10, 50 and 200 |
| `test_exclude_key` | The excluded key never appears in the results |
| `test_k_larger_than_pool` | Asking for more results than there are candidates returns all of them |

The heap test is the key one. A full sort is simple enough to trust, so agreement shows the heap logic is right. It compares distances and not names, because two players with identical vectors tie and either may come first. Breaking the heap's replace condition on purpose makes this test fail, so it does catch heap bugs.

## 9. Web interface

`python3 gui.py` starts a small Flask server on port 8000. Open http://127.0.0.1:8000.

- Type a player name (the box suggests names as you type), choose a season, set K (up to 200), and optionally tick "Include other seasons of the same player".
- The table shows the selected player highlighted, then the K closest matches with their distance and their real, unscaled stats.
- The data is loaded once at startup, and the target's vector comes out of my hash table.
- Routes: `/api/players`, `/api/seasons`, `/api/similar`.

Differences from the command-line tool: the interface decides "same player" by name, since the cleaned CSV has no player-ID column, where the command line uses the ID in the key. It also repeats the candidate filtering instead of calling `find_similar`, so the engine tests do not cover it.

## 10. Limitations and next steps

- **Eras are mixed.** A 2003 season can match a 2025 one, but the league's shot selection changed a lot in between, especially three-pointers.
- **Traded players are one blended row**, which can describe neither team.
- **The shot zones are derived** from distance bands, and exist only for recent seasons.
- **Equal weights are only nominal.** Each feature gets one slot in the distance, but a feature with a few extreme values gets squeezed toward 0 for most players and so matters less in practice.
- **Names must match exactly.** Accents are a problem: "Dončić" will not match "Doncic" in the command line.
- **Per-36 stats are noisy** for players near the 500-minute cutoff.


## 11. How I used AI

The course encourages AI use, and the bootstrap is where I build my own understanding. Here is who did what.

- **Planning:** I used The Data Structures Notebook to scope the project, write the proposal and timeline, find the data source, and decide the features.
- **The hash table (bootstrap):** I wrote `hashtable.py` and `hashtable_test.py` myself, extending my HW06. Claude explained the ideas (hash functions, probing, resizing) and reviewed my code. Its reviews caught several bugs, including inverted empty-slot checks in `locate`, `insert` and `get`, and a load-factor calculation that was O(N), and I fixed each one.
- **Written by Claude:** `engine.py`, `test_engine.py`, `benchmark.py`, (including its lookup benchmark), `gui.py`, and the first draft of this README.
- **Checking:** all of the generated code was reviewed by me and checked with the unit tests and the benchmark.

## 12. References

- Kaggle dataset "NBA Stats (1947-present)" by sumitrodatta, from Basketball-Reference.com data.
- Course materials: the zyBook chapters on hash tables and on heaps and priority queues, and homework 6.
