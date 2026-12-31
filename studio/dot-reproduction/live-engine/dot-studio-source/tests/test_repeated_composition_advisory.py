import unittest
import numpy as np
from qa.repeated_composition_advisory import rank, WIDTH, HEIGHT


class RepeatedCompositionTest(unittest.TestCase):
    def test_identical_nonadjacent_pair_ranks_first(self):
        rng = np.random.default_rng(42)
        a, b, c = [rng.integers(0, 256, (HEIGHT, WIDTH), dtype=np.uint8) for _ in range(3)]
        data = np.repeat(np.stack([a,b,a,c]), 10, axis=0).tobytes()
        result = rank(data, [0,1,2,3,4])
        self.assertEqual(result["ranked_pairs"][0]["shot_pair"], [1,3])
        self.assertEqual(result["ranked_pairs"][0]["max_ssim"], 1.0)
        self.assertNotIn("pass", result)

    def test_fail_on_wrong_actual_duration(self):
        data = np.zeros((40, HEIGHT, WIDTH), np.uint8).tobytes()
        with self.assertRaises(ValueError):
            rank(data, [0,1,2,5])
