import random
import unittest

import pandas as pd

from engine import FEATURES, euclidean, scale_features, top_k_heap, top_k_sorted


def make_candidates(n, dims=10, seed=0):
    """n fake (key, vector) pairs with random vectors."""
    rng = random.Random(seed)
    return [(f"p{i:03d}01_2005", tuple(rng.random() for _ in range(dims)))
            for i in range(n)]


class TestEngine(unittest.TestCase):

    def setUp(self):
        self.cands = make_candidates(200)
        self.target = tuple(random.Random(99).random() for _ in range(10))

    def test_scaled_values(self):
        # Feature j runs j, j+4, j+10, so scaling must give 0.0, 0.4, 1.0.
        data = {"key": ["a01_2001", "b01_2002", "c01_2003"]}
        for j, col in enumerate(FEATURES):
            data[col] = [float(j), float(j + 4), float(j + 10)]
        scaled = scale_features(pd.DataFrame(data))
        for col in FEATURES:
            self.assertAlmostEqual(scaled[col].min(), 0.0)
            self.assertAlmostEqual(scaled[col].max(), 1.0)
            self.assertTrue(scaled[col].between(0.0, 1.0).all())

    def test_distance_to_self(self):
        for _, vec in self.cands:
            self.assertEqual(euclidean(vec, vec), 0.0)

    def test_heap_result_matches_sorted(self):
        # Compare distances, not keys, so ties cannot cause false failures.
        for k in (1, 3, 10, 50, 200):
            heap = [d for d, _ in top_k_heap(self.target, self.cands, k)]
            ref = [d for d, _ in top_k_sorted(self.target, self.cands, k)]
            self.assertEqual(heap, ref, f"k={k}")

    def test_exclude_key(self):
        skip = self.cands[7][0]
        result = top_k_heap(self.cands[7][1], self.cands, 10, exclude_key=skip)
        self.assertNotIn(skip, [key for _, key in result])

    def test_k_larger_than_pool(self):
        result = top_k_heap(self.target, self.cands, 10_000)
        self.assertEqual(len(result), len(self.cands))


if __name__ == "__main__":
    unittest.main()