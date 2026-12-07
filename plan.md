1. Project Title & Domain Goal
Title: Basketball Player Similarity & Shot Profile Engine
Domain Goal: Evaluate NBA player similarity by combining traditional box-score counting stats (PTS, REB, AST, STL, BLK) with shot zone selection profiles (% Rim, % Paint, % Mid-Range, % Corner 3, % Above-Break 3). The system applies min-max normalization with equal 50/50 weighting between pure stats and shot selection, allowing users to query similar players based on play style rather than raw scoring volume alone.
2. Relevant zyBook Chapters & Course Schedule Topics
zyBook Chapter 7 (Hash Tables - HW06): Custom Hash Table implementation for O(1) player vector retrieval.
zyBook Chapter 10 (Heaps & Priority Queues - EX30, HW09): Top-K similarity ranking using a Min-Heap (O(N \log K)).
zyBook Chapter 13 (Comparing Search Structures - EX37): Performance benchmarking across custom Hash Tables, Python dict, and pandas DataFrames.
zyBook Chapter 13 (LRU Cache - EX39) [Stretch Goal]: Caching frequent query results using a Hash Map + Doubly-Linked List (O(1)).
3. Data Sources
Kaggle NBA Player Stats & Basketball-Reference Shot Zone Data: CSV files containing per-game box-score stats and shot distance/zone distributions for active NBA players.
4. Core Data Structure(s) & High-Level Libraries
Core Data Structures: Custom HashTable (open addressing with linear probing and dynamic resizing) and MinHeap / heapq.
High-Level Libraries: pandas (for CSV loading and initial data cleaning), time (for latency micro-benchmarking), and unittest (for verification).
5. Bootstrap Subproject Activity
HW06 Extension (Hash Table Mechanics): Extending the C Hash Table concepts from HW06 into Python. Build a custom HashTable class in Python from scratch supporting insert(), get(), key updates, and dynamic table doubling at a load factor threshold of 0.75.
Benchmarking: Profile lookup latency across N player vectors comparing the custom HashTable, Python’s built-in C-optimized dict, and pandas.DataFrame indexed row selection.
6. 10–15 Hour Milestone Timeline
Date / Milestone
Planned Activity
Hours
Mon, Nov 2 – Sun, Nov 8
Data Ingestion & Normalization: Download NBA CSV data; write data loader and min-max feature scaler (50% stats, 50% shot zones).
2.5 hrs
Mon, Nov 9 – Sun, Nov 15
Bootstrap Subproject: Implement custom Python HashTable class with dynamic resizing. Profile lookup latency against dict and pandas.
3.5 hrs
Mon, Nov 16 – Sun, Nov 22
Similarity Engine & Top-K Heap: Build vector distance calculator (Euclidean/Cosine) and Top-K retrieval engine using heapq. Build CLI query interface.
3.5 hrs
Mon, Nov 23 – Sun, Nov 29
Testing & Stretch Goals: Write unittest suite (test_engine.py). Implement LRU Cache or matplotlib radar chart visualization if time permits.
2.5 hrs
Mon, Nov 30 – Wed, Dec 2
Benchmarking & Video Demo: Run benchmark.py scaling experiments (N=100 \dots 5000). Record the 2–5 minute video demonstration ahead of the final submission deadline (Dec 7/9).
2.0 hrs
Note: HW06 was completed on Oct 26, so the Bootstrap extension starts cleanly after your completed homework.
7. unittest & Performance Analysis Plan
unittest Suite (test_engine.py):
HashTable: Test insert/get, key overwrite, missing key handling (KeyError), and table capacity doubling during dynamic resize.
Scaler & Metrics: Validate 0–1 feature bounds, equal 50/50 weighting, and $0.0$ distance for identical player vectors.
Top-$K$ Search: Verify heap ordering, top-$K$ extraction accuracy, and boundary conditions ($K=1$, $K > N$).
Performance Analysis (benchmark.py):
Lookup Latency: Compare microsecond retrieval speeds for custom HashTable vs. Python dict vs. pandas.DataFrame index queries across scaling dataset sizes ($N$).
Top-$K$ Extraction: Measure runtime of $O(N \log K)$ Min-Heap top-$K$ search vs. $O(N \log N)$ full dataset sort (pandas.sort_values()) as $N$ grows up to 5,000 player entries.
8. Risks & Fallback Plan
Risk: Missing or incomplete shot zone data for certain low-volume bench players in the dataset.
Fallback: Filter the dataset during preprocessing to only include players with a minimum threshold of total shot attempts (e.g., $\ge 50$ total field goals attempted), ensuring clean 10-feature vectors for all candidates.