import sys, tempfile, unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
import gate


class GateTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.out = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def check(self, name):
        return gate.run(ROOT / "data" / name, ROOT / "rules.json", self.out)

    def test_good_batch_publishes_only_clean_rows(self):
        r = self.check("orders_good.csv")
        self.assertEqual((r["rows"], r["bad"], r["passed"]), (97, 2, True))
        self.assertEqual(len((self.out / "clean.csv").read_text().splitlines()), 96)

    def test_bad_batch_blocks_and_removes_old_output(self):
        self.check("orders_good.csv")
        r = self.check("orders_bad.csv")
        self.assertFalse(r["passed"])
        self.assertEqual(r["failures_by_rule"]["order_id_unique"], 2)
        self.assertEqual(r["failures_by_rule"]["order_id_present"], 1)
        self.assertFalse((self.out / "clean.csv").exists())


if __name__ == "__main__":
    unittest.main()
