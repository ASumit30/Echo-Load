"""Regression tests for predeclared splits, saturation and reported outputs."""
import json
from pathlib import Path
import unittest

import numpy as np

import experiment as e


class ProtocolTests(unittest.TestCase):
    def test_no_overlapping_target_roles(self):
        self.assertEqual(len(e.window_keys()), 49)
        self.assertEqual(len(set(e.window_keys())), 49)
        roles = [e.LOCAL_FIT, e.LOCAL_REF, e.LOCAL_CAL, e.NORMAL_TEST]
        for i, left in enumerate(roles):
            for right in roles[i+1:]:
                self.assertTrue(all(abs(a-b) >= 2 for a in left for b in right))
        self.assertEqual(max(e.TARGET_CAL)+2+12, min(e.NORMAL_TEST))
        self.assertEqual([len(r) for r in roles], [6, 6, 10, 5])
        self.assertEqual(len(e.TARGET_CAL), 19)
        self.assertEqual(len(e.FAULTS) * len(e.FAULT_TEST), 20)

    def test_finite_cutoff_requires_enough_calibration(self):
        self.assertTrue(np.isinf(e.calibration.conformal_cutoff(np.arange(12), .05)))
        self.assertTrue(np.isinf(e.calibration.conformal_cutoff(np.arange(18), .05)))
        self.assertEqual(e.calibration.conformal_cutoff(np.arange(19), .05), 18)
        self.assertEqual(e.calibration.conformal_cutoff(np.arange(10), .1), 9)

    def test_saturation_and_extended_rank_tail(self):
        ref = np.arange(12, dtype=float)
        cal = np.arange(12, 24, dtype=float)
        heldout = np.array([24., 100.])
        fcal = e.calibration.frozen(ref, cal)
        ftest = e.calibration.frozen(ref, heldout)
        self.assertFalse(np.any(ftest > e.calibration.conformal_cutoff(fcal, .1)))
        rcal = e.calibration.extended_rank(ref, cal)
        rtest = e.calibration.extended_rank(ref, heldout)
        self.assertTrue(np.all(rtest > e.calibration.conformal_cutoff(rcal, .1)))

    def test_simulation_reproducible_and_distinguishes_models(self):
        x = e.simulate()
        self.assertEqual(x, e.simulate())
        self.assertEqual({k:v["alarms"] for k,v in x["cases"].items()},
                         {"iid_normal":1046, "ar1_normal":1881, "shifted_test":3263})


class ResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = json.loads((Path(__file__).parent / "results.json").read_text())

    def check_result(self, result):
        rows = result["predictions"]
        self.assertEqual(len(rows), 25)
        self.assertEqual(sum(r["truth"] == 0 for r in rows), 5)
        self.assertEqual(sum(r["truth"] == 1 for r in rows), 20)
        self.assertEqual(len({(r["file"], r["start_seconds"]) for r in rows}), 25)
        self.assertTrue(all(r["alarm"] == (r["score"] > result["threshold"]) for r in rows))
        self.assertEqual(sum(r["alarm"] for r in rows if r["truth"] == 0),
                         result["metrics"]["false_alarms"])
        self.assertEqual(sum(r["alarm"] for r in rows if r["truth"] == 1),
                         result["metrics"]["hits"])
        for name, body in result["by_fault_file"].items():
            self.assertEqual(body["count"], 5)
            self.assertEqual(body["hits"], sum(r["alarm"] for r in rows if r["file"] == name))

    def test_source_results_and_recalibration(self):
        self.assertEqual(self.p["archive_sha256"], e.ARCHIVE_SHA)
        self.assertEqual(self.p["selected_unique_windows"], 49)
        for family in self.p["source"].values():
            self.assertTrue(family["source_replayed"])
            for m in family["methods"].values():
                a, b = m["source_only"], m["target_calibrated"]
                self.check_result(a)
                self.check_result(b)
                self.assertEqual([r["score"] for r in a["predictions"]],
                                 [r["score"] for r in b["predictions"]])
                self.assertEqual(b["threshold"], max(m["target_calibration_scores"]))
                self.assertEqual(a["metrics"]["auc"], b["metrics"]["auc"])

    def test_local_results(self):
        for m in self.p["local"].values():
            self.check_result(m)
            self.assertEqual(m["threshold"], max(m["calibration_scores"]))


if __name__ == "__main__":
    unittest.main()
