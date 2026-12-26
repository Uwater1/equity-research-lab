import unittest
from experiment import CASES, check, lagged_pnl, metrics


class Tests(unittest.TestCase):
    def test_all_fixtures(self):
        for case in CASES:
            with self.subTest(case=case):
                self.assertTrue(check(case)["passed"], check(case))

    def test_no_future_information(self):
        self.assertEqual(lagged_pnl([0.1, 0.1], [0, 0]),
                         lagged_pnl([0.1, 0.1], [0, 1]))

    def test_invalid(self):
        for values, decisions in [([], []), ([0.1], []), ([0.1], [-1])]:
            with self.assertRaises(ValueError):
                lagged_pnl(values, decisions)
        with self.assertRaises(ValueError):
            metrics([-1])

    def test_cost_monotonic(self):
        returns = [0.1, 0.2, 0.1]
        exposure = [1, 0, 1]
        self.assertLess(sum(lagged_pnl(returns, exposure, 0.01)),
                        sum(lagged_pnl(returns, exposure, 0)))
