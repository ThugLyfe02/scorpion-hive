import unittest
from hive.benchmarks import benchmark,p95

class BenchmarkTest(unittest.TestCase):
    def test_matched_cases_and_accounting(self):
        result=benchmark(8,2,1)
        self.assertTrue(result["all_contracts_passed"])
        self.assertEqual([r["case"] for r in result["results"]],
            ["serial","concurrent","concurrent_with_diagnostics"])
        for r in result["results"]:
            self.assertEqual(r["journeys"],8)
            self.assertEqual(r["store_calls"],24)
            self.assertEqual(r["duplicate_xp"],0)
            self.assertTrue(r["contract_passed"])
            self.assertGreater(r["journeys_per_second"],0)
    def test_limits(self):
        for args in ((10000,4,1),(8,99,1),(8,4,0)):
            with self.assertRaises(ValueError):benchmark(*args)
        self.assertEqual(p95(list(range(1,101))),95)
