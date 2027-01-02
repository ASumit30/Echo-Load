"""Leakage, threshold, pairing and published-prediction regression checks."""
import json
from pathlib import Path
import unittest

import numpy as np
from sklearn.metrics import roc_auc_score

import experiment as e
simulation = e.load_module("echo_viii_l_simulation", Path(__file__).parent / "simulation.py")


def fake_records():
    return [dict(bearing=i, family=family, stage=stage, truth=int(stage > 0), file=name)
            for i, family, stage, name in e.identities()]


class ProtocolTests(unittest.TestCase):
    def test_twenty_bearings_three_unique_stages(self):
        rows = fake_records()
        self.assertEqual(len(rows), 60)
        self.assertEqual(len({r["file"] for r in rows}), 60)
        for bearing in range(1, 21):
            self.assertEqual([r["stage"] for r in rows if r["bearing"] == bearing], [0, 1, 2])
        self.assertEqual(len(e.acquire.registry_hashes()), 60)

    def test_calibration_excludes_test_specimen_and_all_faults(self):
        rows = fake_records()
        scores = np.asarray([float(r["bearing"] + r["stage"]) for r in rows])
        thresholds, ids, _ = e.grouped_thresholds(rows, scores)
        self.assertEqual(ids["even_test"], list(range(1, 21, 2)))
        self.assertEqual(ids["odd_test"], list(range(2, 21, 2)))
        changed = scores.copy()
        changed[next(i for i,r in enumerate(rows) if r["bearing"] == 2 and r["stage"] == 0)] = 1000
        changed[[i for i,r in enumerate(rows) if r["stage"] > 0]] += 10000
        new, _, _ = e.grouped_thresholds(rows, changed)
        self.assertEqual(thresholds["even_test"], new["even_test"])
        self.assertNotEqual(thresholds["odd_test"], new["odd_test"])
        faults_only = scores.copy()
        faults_only[[i for i,r in enumerate(rows) if r["stage"] > 0]] += 10000
        self.assertEqual(thresholds, e.grouped_thresholds(rows, faults_only)[0])

    def test_strict_cutoff_and_saturation(self):
        self.assertEqual(e.calibration.conformal_cutoff(np.arange(10), .1), 9)
        self.assertTrue(np.isinf(e.calibration.conformal_cutoff(np.arange(10), .05)))
        ref = np.arange(12, dtype=float)
        cal = e.calibration.frozen(ref, np.arange(12,24, dtype=float))
        held = e.calibration.frozen(ref, np.array([100.]))
        self.assertFalse(bool(held[0] > e.calibration.conformal_cutoff(cal, .1)))

    def test_within_bearing_ranking_counts_ties(self):
        rows = fake_records()
        scores = np.array([0. if r["stage"] == 0 else 1. if r["stage"] == 1 else 0. for r in rows])
        out = e.summarize(rows, scores, scores > .5, set(range(1,21)))
        self.assertEqual(out["paired_ranking"], {"greater":20,"equal":20,"less":0})
        self.assertEqual((out["bearing_any"], out["bearing_both"]), (20,0))

    def test_cross_fold_simulation_is_deterministic_and_not_independent(self):
        a = simulation.simulate()
        self.assertEqual(a, simulation.simulate())
        self.assertEqual(a["false_alarm_histogram"]["0"], 0)
        self.assertGreater(a["control_fraction_zero"], .10)


class ResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        here = Path(__file__).parent
        cls.primary = json.loads((here / "results.json").read_text())
        cls.centered = json.loads((here / "centered_results.json").read_text())

    def test_data_identity_and_input_clipping(self):
        self.assertEqual(self.primary["records"], self.centered["records"])
        self.assertEqual(len(self.primary["records"]), 60)
        self.assertEqual(len({r["sha256"] for r in self.primary["records"]}), 60)
        for result in (self.primary, self.centered):
            for clip in result["gain_clipped_samples"].values():
                self.assertEqual(len(clip), 60)
                self.assertTrue(all(0 <= v <= 32000 for v in clip))
        h2 = next(i for i,r in enumerate(self.primary["records"]) if r["file"] == "H_2_0.mat")
        self.assertEqual(self.primary["gain_clipped_samples"]["1.0"][h2], 32000)
        self.assertEqual(sum(self.primary["gain_clipped_samples"]["0.1"]), 0)

    def test_all_predictions_recompute_from_fold_thresholds(self):
        for result in (self.primary, self.centered):
            rows = result["records"]
            labels = [r["truth"] for r in rows]
            for source in result["results"].values():
                self.assertTrue(source["source_replayed"])
                for methods in source["gains"].values():
                    for method in methods.values():
                        scores = np.asarray(method["scores"])
                        self.assertEqual(len(scores), 60)
                        pred = method["source_only"]
                        np.testing.assert_array_equal(pred["alarms"], scores > pred["threshold"])
                        t, ids, flags = e.grouped_thresholds(rows, scores)
                        calibrated = method["target_calibrated"]
                        self.assertEqual(t, calibrated["thresholds"])
                        self.assertEqual(ids, calibrated["calibration_bearing_ids"])
                        np.testing.assert_array_equal(flags, calibrated["alarms"])
                        for cond in (pred, calibrated):
                            a = cond["all"]
                            self.assertEqual(a["false_alarms"], sum(x and not y for x,y in zip(cond["alarms"],labels)))
                            self.assertEqual(a["hits"], sum(x and y for x,y in zip(cond["alarms"],labels)))
                            self.assertAlmostEqual(a["auc"], roc_auc_score(labels, scores))
                            self.assertEqual((a["healthy"],a["fault"]), (20,40))
                            self.assertEqual((cond["without_ball"]["healthy"],cond["without_ball"]["fault"]), (15,30))

    def test_source_thresholds_do_not_change_in_posthoc_check(self):
        for family in ("fan", "pump"):
            for gain in e.GAINS:
                for method in self.primary["results"][family]["gains"][gain]:
                    a=self.primary["results"][family]["gains"][gain][method]["source_only"]["threshold"]
                    b=self.centered["results"][family]["gains"][gain][method]["source_only"]["threshold"]
                    self.assertEqual(a,b)
        self.assertIn("posthoc_preprocessing", self.centered)


if __name__ == "__main__":
    unittest.main()
