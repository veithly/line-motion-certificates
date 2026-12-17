import random
import unittest
from dataclasses import replace
from itertools import combinations, product
from unittest.mock import patch

import line_motion_certificates as lm


def exhaustive(rows, rates):
    candidates = []
    for path in product(*rows):
        score = sum(c for _, c in path)
        score += sum(r*abs(a[0]-b[0]) for r, a, b in zip(rates, path, path[1:]))
        candidates.append((score, tuple(x for x, _ in reversed(path))))
    score, rev = min(candidates)
    return score, rev[::-1]


def quadratic(rows, rates):
    last = {x: (c, (x,)) for x, c in rows[0]}
    for r, row in zip(rates, rows[1:]):
        last = {y: min((v+r*abs(x-y)+c, (y,)+p)
                       for x, (v, p) in last.items()) for y, c in row}
    v, p = min(last.values())
    return v, p[::-1]


class MotionTests(unittest.TestCase):
    def check(self, rows, rates, ref):
        c = lm.solve(rows, rates)
        self.assertEqual((c.cost, c.path), ref(rows, rates))
        self.assertTrue(lm.verify(rows, c, rates))

    def test_exhaustive(self):
        pool = []
        for length in (1, 2):
            for xs in combinations((-2, 0, 3), length):
                for costs in product((-1, 2), repeat=length):
                    pool.append(tuple(zip(xs, costs)))
        self.assertEqual(len(pool), 18)
        for rows in product(pool, repeat=3):
            for rates in ((0, 2), (1, 1), (3, 0)):
                self.check(rows, rates, exhaustive)

    def test_random(self):
        rng = random.Random(816)
        for _ in range(600):
            rows = [[(x, rng.randrange(-50, 60))
                     for x in sorted(rng.sample(range(-50, 55), rng.randrange(1, 15)))]
                    for _ in range(rng.randrange(1, 12))]
            rates = [rng.randrange(6) for _ in rows[1:]]
            self.check(rows, rates, quadratic)

    def test_empty_generators_and_ties(self):
        self.assertEqual(lm.solve([]), lm.Certificate(0, (), ()))
        self.assertTrue(lm.verify([], lm.solve([])))
        rows = [[(0, 2), (3, 2)], [(-1, 1), (8, 1)]]
        c = lm.solve((iter(row) for row in rows), iter([0]))
        self.assertEqual(c.path, (0, -1))
        self.assertTrue(lm.verify(rows, replace(c, path=(3, 8)), 0))
        self.check([[(8, -4), (60, -4)]], [], exhaustive)

    def test_independent_verifier(self):
        rows = [[(1, 2)], [(2, 4), (5, 3)], [(1, -2)]]
        c = lm.solve(rows, 3)
        with patch.object(lm, "_step", side_effect=AssertionError):
            self.assertTrue(lm.verify(rows, c, 3))
            for bad in (None, replace(c, cost=True), replace(c, cost=c.cost+1),
                        replace(c, path=(1, 5, 1)), replace(c, path=(1, False, 1)),
                        replace(c, path=(1, 7, 1)), replace(c, path=()),
                        replace(c, profiles=((), ())), replace(c, profiles=()),
                        replace(c, profiles=(True, ())), replace(c, profiles=((True, 1, 1), ())),
                        replace(c, profiles=((2, 100, 0), c.profiles[1])),
                        replace(c, profiles=((0, 0, 0), (0, 0, 0))),
                        replace(c, profiles=tuple(tuple(v+1 for v in p) for p in c.profiles))):
                self.assertFalse(lm.verify(rows, bad, 3))

    def test_impossible_optimum_claim(self):
        rows = [[(0, 0)], [(0, 2), (2, 7)]]
        c = lm.solve(rows, 1)
        self.assertFalse(lm.verify(rows, replace(c, path=(0, 2), cost=9)))
        self.assertFalse(lm.verify(rows, replace(c, path=(0, 2), cost=9,
                                                 profiles=((0, 8),))))

    def test_big_and_long(self):
        b = 10**250
        self.check([[(-b, -b), (2*b, b)], [(b, 4)], [(0, -b)]], [b, b], quadratic)
        rows = [[(i, -1)] for i in range(3000)]
        c = lm.solve(rows)
        self.assertEqual((c.cost, c.path), (-1, tuple(range(3000))))
        self.assertTrue(lm.verify(rows, c))

    def test_invalid(self):
        for rows, r in (([[]], 2), ([[(1, 0), (1, -1)]], 2), ([[(2, 1), (0, 0)]], 1),
                        ([[(True, 1)]], 1), ([[(1, 0.5)]], 1), ([], -1), ([], False),
                        ([[(3, 0)], [(0, 2)]], []), ([[(0, 1)]], [3]),
                        ([[(3, 0)], [(0, 2)]], [True]), ([[(1, 2)], [(0, 2)]], [-1])):
            with self.assertRaises((ValueError, TypeError)):
                lm.solve(rows, r)
            with self.assertRaises((ValueError, TypeError)):
                lm.verify(rows, None, r)


if __name__ == "__main__":
    unittest.main()
