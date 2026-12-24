import unittest
import pandas as pd
import numpy as np
from analysis import load_data, audit, select_population, summarize, sql_comparison


class TestHMDA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.raw = load_data()
        cls.pop = select_population(cls.raw)

    def test_data_integrity(self):
        q = audit(self.raw)
        self.assertEqual(q["rows"], 6830)
        self.assertEqual(q["duplicate_source_rows"], 0)
        self.assertEqual(q["missing_by_column"]["income"], 342)
        self.assertEqual(q["action_counts"]["3"], 691)

    def test_group_totals_and_denials(self):
        summary = summarize(self.pop)
        self.assertEqual(summary.n.tolist(), [1024, 2299, 1751, 1756])
        self.assertEqual(summary.denied.tolist(), [211, 215, 143, 122])
        self.assertEqual(summary.n.sum(), 6830)
        self.assertEqual(summary.denied.sum(), 691)
        self.assertAlmostEqual(summary.denial_pct.iloc[0], 100*211/1024)

    def test_inclusive_right_boundary(self):
        df = pd.DataFrame({
            "loan_amount": [1, 250000, 250001, 500000, 500001, 750000, 750001],
            "denied": [0, 1, 0, 1, 0, 0, 1],
            "income": [100, np.nan, 200, 300, 400, 500, 600],
        })
        summary = summarize(df)
        self.assertEqual(summary.n.tolist(), [2, 2, 2, 1])
        self.assertEqual(summary.denied.tolist(), [1, 1, 0, 1])
        self.assertEqual(summary.missing_income.tolist(), [1, 0, 0, 0])

    def test_sql_matches_pandas(self):
        sql, check = sql_comparison(self.raw, summarize(self.pop))
        self.assertTrue(check["all_counts_equal"])
        self.assertTrue(check["all_denied_equal"])
        self.assertLess(check["max_abs_difference_percentage_points"], 1e-12)
        self.assertEqual(len(sql), 4)

    def test_missing_income_sensitivity(self):
        all_records = summarize(self.pop)
        known = summarize(self.pop.dropna(subset=["income"]))
        self.assertEqual(known.n.sum(), 6488)
        self.assertTrue((all_records.denial_pct.iloc[0] > all_records.denial_pct.iloc[1:]).all())
        self.assertTrue((known.denial_pct.iloc[0] > known.denial_pct.iloc[1:]).all())


if __name__ == "__main__":
    unittest.main()
