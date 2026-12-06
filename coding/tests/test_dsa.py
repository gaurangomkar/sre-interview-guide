import unittest

from solutions import dsa


class TestDSA(unittest.TestCase):
    def test_two_sum(self):
        self.assertEqual(dsa.two_sum([3, 9, 4, 7], 11), (2, 3))
        self.assertIsNone(dsa.two_sum([1, 2], 10))

    def test_max_in_window(self):
        times = [0, 10, 20, 59, 60, 61, 62, 200]
        self.assertEqual(dsa.max_in_window(times, 60), 6)  # 10 through 62
        self.assertEqual(dsa.max_in_window([], 60), 0)

    def test_merges(self):
        self.assertEqual(
            dsa.merge_sorted([1, 4, 9], [2, 3, 10, 11]), [1, 2, 3, 4, 9, 10, 11]
        )
        self.assertEqual(
            dsa.merge_k_sorted([[1, 5], [2, 6], [0, 7]]), [0, 1, 2, 5, 6, 7]
        )

    def test_top_k(self):
        self.assertEqual(dsa.top_k({"/a": 5, "/b": 9, "/c": 1}, 2), ["/b", "/a"])

    def test_balanced(self):
        self.assertTrue(dsa.balanced('{"a": [1, (2)]}'))
        self.assertFalse(dsa.balanced("([)]"))
        self.assertFalse(dsa.balanced("(("))

    def test_first_bad(self):
        versions = list(range(1000))
        calls = []

        def is_bad(v):
            calls.append(v)
            return v >= 613

        self.assertEqual(dsa.first_bad(versions, is_bad), 613)
        self.assertLessEqual(len(calls), 10)
        self.assertIsNone(dsa.first_bad([1, 2], lambda v: False))

    def test_count_in_range(self):
        self.assertEqual(dsa.count_in_range([1, 3, 3, 5, 8], 3, 8), 3)

    def test_start_order(self):
        deps = {"web": ["api"], "api": ["db", "cache"], "worker": ["db"]}
        order = dsa.start_order(deps)
        for svc, ds in deps.items():
            for d in ds:
                self.assertLess(order.index(d), order.index(svc))
        with self.assertRaises(ValueError):
            dsa.start_order({"a": ["b"], "b": ["a"]})

    def test_blast_radius(self):
        deps = {"web": ["api"], "api": ["db"], "worker": ["db"], "admin": ["web"]}
        self.assertEqual(
            dsa.blast_radius(deps, "db"), {"api", "worker", "web", "admin"}
        )
        self.assertEqual(dsa.blast_radius(deps, "admin"), set())

    def test_merge_intervals(self):
        self.assertEqual(
            dsa.merge_intervals([[5, 8], [1, 3], [2, 4], [8, 9]]), [[1, 4], [5, 9]]
        )

    def test_lru(self):
        c = dsa.LRUCache(2)
        c.put("a", 1)
        c.put("b", 2)
        self.assertEqual(c.get("a"), 1)
        c.put("c", 3)  # evicts b, the least recently used
        self.assertIsNone(c.get("b"))
        self.assertEqual(c.get("a"), 1)
        self.assertEqual(c.get("c"), 3)


if __name__ == "__main__":
    unittest.main()
