"""Check frozen selection, holdout boundaries, calibration and scores."""
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from sklearn.metrics import roc_auc_score

import experiment as e
simulation=e.load_module("echo_viii_m_simulation",Path(__file__).parent/"simulation.py")


def artificial_items():
    rng=np.random.default_rng(4711)
    out=[]
    for d in e.DEVICES:
        roles=["fit"]*3+["reference"]*3+["calibration"]*4+["normal_test"]*10+["anomaly_test"]*10
        for i,role in enumerate(roles):
            truth=int(role=="anomaly_test")
            label="normal" if not truth else d+("_1" if i<25 else "_2")
            out.append(dict(device=d,role=role,truth=truth,label=label,path=f"{d}/{i}",
                recording_date="2026-01-01",feature=(rng.random(9),0.,rng.random(20),None)))
    return out


class ProtocolTests(unittest.TestCase):
    def test_selection_locks_roles_and_recording_conditions(self):
        rows=e.acquire.selections()
        self.assertEqual(len(rows),120)
        self.assertEqual(len({r["sha256"] for r in rows}),120)
        for device in e.DEVICES:
            group=[r for r in rows if r["device"]==device]
            train={r["condition_id"] for r in group if r["role"] in ("fit","reference","calibration")}
            test={r["condition_id"] for r in group if r["role"] in ("normal_test","anomaly_test")}
            self.assertEqual(len(train),1)
            self.assertTrue(train.isdisjoint(test))
            self.assertEqual([sum(r["role"]==role for r in group) for role in
                ("fit","reference","calibration","normal_test","anomaly_test")],[3,3,4,10,10])

    def test_target_cutoff_finite_at_twenty_but_not_ten_percent(self):
        self.assertEqual(e.target_calibration(np.array([0.,1.,2.,3.])),3.)
        self.assertTrue(np.isinf(e.calibration.conformal_cutoff([0.,1.,2.,3.],.1)))
        self.assertFalse(3. > e.target_calibration(np.array([0.,1.,2.,3.])))

    def test_target_anomalies_do_not_change_local_thresholds(self):
        rows=artificial_items()
        original=e.local_eval(rows)
        altered=artificial_items()
        for r in altered:
            if r["role"]=="anomaly_test":
                v,f,s,m=r["feature"]
                r["feature"]=(v+1000,f,s+1000,m)
        changed=e.local_eval(altered)
        for method in original:
            for d in e.DEVICES:
                a=original[method]["per_device"][d]
                b=changed[method]["per_device"][d]
                self.assertEqual(a["calibration_scores"],b["calibration_scores"])
                self.assertEqual(a["metrics"]["threshold"],b["metrics"]["threshold"])

    def test_corrupted_first_file_is_rejected(self):
        row=e.acquire.selections()[0]
        with tempfile.TemporaryDirectory() as temp:
            p=Path(temp)/row["path"]
            p.parent.mkdir(parents=True)
            p.write_bytes(b"not the original WAV")
            with self.assertRaisesRegex(ValueError,"checksum mismatch"):
                e.load_target(Path(temp))

    def test_scalar_simulation_is_deterministic(self):
        s=simulation.simulate()
        self.assertEqual(s,simulation.simulate())
        self.assertEqual({k:v["alarms"] for k,v in s["cases"].items()},
                         {"iid_normal":9983,"ar1_normal":13064,"shifted_normal":20543})


class ResultsTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p=json.loads((Path(__file__).parent/"results.json").read_text())

    def validate(self,entry,which=None):
        paths=entry["test_paths"]
        rows={r["path"]:r for r in self.p["records"]}
        subset=[rows[p] for p in paths]
        scores=np.asarray(entry["scores"])
        self.assertEqual(len(paths),20)
        self.assertEqual(len(set(paths)),20)
        y=[r["truth"] for r in subset]
        metrics=entry[which] if which else entry["metrics"]
        self.assertEqual(metrics["alarms"],list(scores>metrics["threshold"]))
        self.assertAlmostEqual(metrics["auc"],roc_auc_score(y,scores))
        self.assertEqual(metrics["hits"],sum(a for a,b in zip(metrics["alarms"],y) if b))
        self.assertEqual(metrics["false_alarms"],sum(a for a,b in zip(metrics["alarms"],y) if not b))
        if which != "source_only":
            self.assertEqual(metrics["threshold"],max(entry["calibration_scores"]))

    def test_every_original_is_accounted_for(self):
        self.assertEqual(self.p["selection_sha256"],e.acquire.SELECTION_SHA)
        self.assertEqual(len(self.p["records"]),120)
        selected=e.acquire.selections()
        self.assertEqual([r["sha256"] for r in self.p["records"]],[r["sha256"] for r in selected])
        self.assertEqual(sum(r["clip_samples"] for r in self.p["records"]),self.p["clipped_samples"])

    def test_each_source_prediction_and_threshold(self):
        for source in self.p["source"].values():
            self.assertTrue(source["source_replayed"])
            for method in source["methods"].values():
                self.assertEqual(len(method["per_device"]),4)
                for entry in method["per_device"].values():
                    self.validate(entry,"source_only")
                    self.validate(entry,"target_calibrated")
                mean=np.mean([r["source_only"]["auc"] for r in method["per_device"].values()])
                self.assertAlmostEqual(mean,method["macro_auc"])

    def test_each_local_prediction_and_threshold(self):
        for method in self.p["local"].values():
            self.assertEqual(len(method["per_device"]),4)
            for entry in method["per_device"].values():
                self.validate(entry)
            self.assertAlmostEqual(np.mean([r["metrics"]["auc"] for r in method["per_device"].values()]),
                                   method["macro_auc"])


if __name__=="__main__":
    unittest.main()
