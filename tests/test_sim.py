import io, json, os, unittest
from contextlib import redirect_stdout
from stablecoin_stress.cli import main
from stablecoin_stress.sim import coverage, outflows, run

EX = os.path.join(os.path.dirname(__file__), "..", "examples")
R = {"supply": 100, "assets": [{"amount": 10, "settle_hours": 0}, {"amount": 90, "settle_hours": 2, "haircut": 0.1}]}


class T(unittest.TestCase):
    def test_outflows(self):
        self.assertAlmostEqual(sum(outflows(100, {"hours": 4, "total_fraction": 0.2})), 20)
        f = outflows(100, {"hours": 4, "total_fraction": 0.2, "shape": "front"})
        self.assertGreater(f[0], f[-1])

    def test_survives_slow_run(self):
        r = run(R, {"hours": 10, "total_fraction": 0.3})
        self.assertTrue(r["survived"])

    def test_fails_fast_run_and_counts_loss(self):
        r = run(R, {"hourly_fractions": [0.05, 0.1, 0.1]})
        self.assertFalse(r["survived"]); self.assertEqual(r["first_shortfall_hour"], 1)
        self.assertGreater(r["fire_sale_loss"], 0); self.assertLess(r["backing_ratio_after"], 1.0)

    def test_coverage(self):
        self.assertAlmostEqual(coverage(R, 0), 0.10); self.assertAlmostEqual(coverage(R, 2), 1.0)

    def test_cli(self):
        with redirect_stdout(io.StringIO()):
            rc = main([os.path.join(EX, "reserves.example.json"), os.path.join(EX, "scenarios.json")])
        self.assertIn(rc, (0, 1))


if __name__ == "__main__":
    unittest.main()
