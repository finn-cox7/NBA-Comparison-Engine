"""Benchmarks. Run from the project root:
 
    python3 benchmark.py
 
Every number is the median of REPEATS runs.
"""
import random
import statistics
import time
 
from engine import (build_vectors, load_players, scale_features,
                    top_k_heap, top_k_sorted)
from hashtable import HashTable
 
SIZES = [100, 500, 1000, 2500, 5000, 9000]
KS = [1, 10, 100, 1000]
REPEATS = 7
 
 
def median_time(fn, repeats=REPEATS):
    """Run fn() `repeats` times and return the median time in seconds."""
    times = []
    for _ in range(repeats):
        t0 = time.perf_counter()
        fn()
        times.append(time.perf_counter() - t0)
    return statistics.median(times)
 
 
def print_table(title, headers, rows):
    print(f"\n{title}")
    print("  ".join(f"{h:>12}" for h in headers))
    for row in rows:
        print("  ".join(f"{v:>12}" for v in row))
 
 
# ------------------------------------------------- 1. lookup

def bench_lookup(vectors, sizes=(100, 1_000, 10_000, 100_000), n_lookups=2000):
    """Compare HashTable.get against dict[key] lookups.

    vectors: list of (key, vector) pairs, already shuffled.
    Returns a list of (N, table_us, dict_us, ratio), where the first two are
    microseconds per single lookup and ratio = table_us / dict_us.
    """
    results = []
    for N in sizes:
        pool = vectors[:N]

        table = HashTable()
        for k, v in pool:
            table.insert(k, v)
        d = dict(pool)

        # Same lookup keys for both structures.
        pool_keys = [k for k, _ in pool]
        keys = random.Random(1).choices(pool_keys, k=n_lookups)

        def table_lookups():
            for k in keys:
                table.get(k)

        def dict_lookups():
            for k in keys:
                d[k]

        table_us = median_time(table_lookups) / n_lookups * 1_000_000
        dict_us = median_time(dict_lookups) / n_lookups * 1_000_000
        ratio = round(table_us / dict_us, 3)  # computed before rounding, so it isn't skewed
        results.append((N, round(table_us, 3), round(dict_us, 3), ratio))
    return results


if __name__ == "__main__":
    # Synthetic stand-in data: random string keys, small vectors.
    rng = random.Random(0)
    vectors = [(f"key{i}", [rng.random() for _ in range(4)]) for i in range(100_000)]
    rng.shuffle(vectors)

    # Correctness check before timing anything.
    t = HashTable()
    for k, v in vectors[:5000]:
        t.insert(k, v)
    assert all(t.get(k) == v for k, v in vectors[:5000])
    try:
        t.get("missing")
        raise AssertionError("expected KeyError")
    except KeyError:
        pass

    print(f"{'N':>8} {'table_us':>10} {'dict_us':>10} {'ratio':>8}")
    for N, tu, du, r in bench_lookup(vectors):
        print(f"{N:>8} {tu:>10.3f} {du:>10.3f} {r:>8.1f}")
 
# ------------------------------------------------ 2. top-K: heap vs sort
 
def bench_topk(vectors, sizes, k=10):
    """End to end (distances included) at a fixed K, as N grows."""
    target = vectors[0][1]
    rows = []
    for n in sizes:
        pool = vectors[:n]
        heap_t = median_time(lambda: top_k_heap(target, pool, k))
        sort_t = median_time(lambda: top_k_sorted(target, pool, k))
        rows.append((n, f"{heap_t * 1000:.2f}", f"{sort_t * 1000:.2f}",
                     f"{sort_t / heap_t:.2f}"))
    return rows
 
 
def bench_topk_by_k(vectors, n, ks):
    """End to end at a fixed N, as K grows."""
    target = vectors[0][1]
    pool = vectors[:n]
    rows = []
    for k in ks:
        heap_t = median_time(lambda: top_k_heap(target, pool, k))
        sort_t = median_time(lambda: top_k_sorted(target, pool, k))
        rows.append((k, f"{heap_t * 1000:.2f}", f"{sort_t * 1000:.2f}",
                     f"{sort_t / heap_t:.2f}"))
    return rows
 
 
def main():
    vectors = build_vectors(scale_features(load_players()))
    random.Random(0).shuffle(vectors)
    sizes = [n for n in SIZES if n <= len(vectors)]
    print(f"{len(vectors)} player-seasons loaded; "
          f"each number is the median of {REPEATS} runs")
 
    rows = bench_lookup(vectors, sizes)
    if rows:
        print_table("Lookup: microseconds per lookup",
                    ["N", "HashTable", "dict", "table/dict"], rows)
    else:
        print("\nLookup benchmark: bench_lookup() is not written yet.")
 
    print_table("Top-K at K=10: milliseconds per query",
                ["N", "heap", "full sort", "sort/heap"],
                bench_topk(vectors, sizes))
 
    n = sizes[-1]
    ks = [k for k in KS if k <= n]
    print_table(f"Top-K at N={n}: milliseconds per query",
                ["K", "heap", "full sort", "sort/heap"],
                bench_topk_by_k(vectors, n, ks))
 
 
if __name__ == "__main__":
    main()