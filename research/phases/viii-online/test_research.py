"""Offline regression tests for the locked online and synthetic comparisons."""
from collections import Counter
from pathlib import Path
import json
import tempfile
import unittest
from unittest.mock import patch

import numpy as np
import acquire
import benchmark as b
import simulation as s
import acquire_extension as ext
import journal

HERE=Path(__file__).resolve().parent

class ResearchTests(unittest.TestCase):
    def test_target_grid(self):
        rows=list(acquire.locked().values())
        self.assertEqual(len(rows),32)
        grid={(r["phone"],r["truth"],r["speed_index"],r["load_index"]) for r in rows}
        expected={(p,y,str(speed),str(load)) for p in "BC" for y in "01"
                  for speed in range(1,5) for load in (0,1)}
        self.assertEqual(grid,expected)
        reserve=acquire.catalog()
        for r in rows:
            self.assertEqual(sum(x["id"]==r["id"] and x["folder"]==r["folder"] and
                                 x["sha256"]==r["sha256"] for x in reserve),1)

    def test_lock_tampering(self):
        with tempfile.TemporaryDirectory() as d:
            fake=Path(d)/"target_lock.csv"
            fake.write_text("incorrect")
            with patch.object(acquire,"ROOT",Path(d)):
                with self.assertRaisesRegex(ValueError,"lock mismatch"):
                    acquire.locked()

    def test_calibration_saturation(self):
        ref=np.arange(12,dtype=float)
        val=b.calibration.frozen(ref,np.array([100.]))
        self.assertAlmostEqual(float(val[0]),np.log(13))
        self.assertTrue(np.isinf(b.calibration.conformal_cutoff(np.arange(12),.05)))
        self.assertEqual(b.calibration.conformal_cutoff(np.arange(12),.1),11)
        p=b.calibration.p_values(np.arange(12),np.array([11.,12.]))
        np.testing.assert_allclose(p,[2/13,1/13])
        self.assertGreater(b.calibration.extended_rank(ref,np.array([100]))[0],np.log(13))

    def test_simulation_deterministic(self):
        a,fa=s.waveform(np.random.default_rng(14),32,38,"periodic")
        c,fc=s.waveform(np.random.default_rng(14),32,38,"periodic")
        np.testing.assert_array_equal(a,c)
        self.assertEqual(fa,fc)
        self.assertEqual(len(a),8192)
        v,fft,fr=s.features(a)
        self.assertEqual(v.shape,(9,))
        self.assertTrue(np.isfinite(fft).all())
        self.assertTrue(29<=fr<=40.9)

    def test_no_target_fit_or_calibration_influence(self):
        rng=np.random.default_rng(4)
        v=rng.normal(size=(48+20,9))
        fft=rng.normal(size=(48+20,80))
        a=s.scores(v,fft)
        v2=np.concatenate([v,rng.normal(size=(5,9))])
        f2=np.concatenate([fft,rng.normal(size=(5,80))])
        c=s.scores(v2,f2)
        for method in s.METHODS:
            np.testing.assert_allclose(a[method],c[method][:len(a[method])])

    def test_simulation_results(self):
        data=json.loads((HERE/"simulation_results.json").read_text())
        self.assertEqual(data["seeds"],list(range(8)))
        rows=data["rows"]
        self.assertEqual(len(rows),8*3*5)
        self.assertEqual(len({(r["repetition"],r["scenario"],r["method"]) for r in rows}),120)
        self.assertTrue(all(r["normal"]==40 and r["fault"]==40 and
                            0<=r["auc"]<=1 and 0<=r["false_positives"]<=40 for r in rows))

    def test_saved_predictions_and_thresholds(self):
        result=json.loads((HERE/"results.json").read_text())
        lock=acquire.locked()
        for rate in ("nominal","reported"):
            for family,body in result["rates"][rate].items():
                self.assertTrue(body["source_replayed"])
                self.assertEqual(body["autoencoder"]["iterations"],50)
                for method,m in body["methods"].items():
                    rows=m["predictions"]
                    self.assertEqual(len(rows),48)
                    self.assertTrue(np.isfinite(m["threshold"]))
                    self.assertEqual(m["five_percent_threshold"],"infinite")
                    for r in rows:
                        self.assertEqual(r["alarm"],r["score"]>m["threshold"])
                    target=rows[16:]
                    self.assertEqual({r["sha256"] for r in target},{r["sha256"] for r in lock.values()})
                    got=b.metrics([r["truth"] for r in target],[r["alarm"] for r in target],
                                  [r["score"] for r in target])
                    self.assertEqual(got,m["target"])
                    self.assertEqual(Counter(r["truth"] for r in target),{0:16,1:16})
                    if method=="frozen":
                        self.assertEqual(got["hits"],0)
                        self.assertEqual(got["false_alarms"],0)

    def test_metrics(self):
        m=b.metrics([0,0,1,1],[0,1,0,1],[0.1,0.9,0.3,0.8])
        self.assertEqual((m["hits"],m["false_alarms"]),(1,1))
        self.assertEqual((m["sensitivity"],m["fpr"]),(0.5,0.5))

    def test_extension_fixed_thresholds_and_counts(self):
        initial=json.loads((HERE/"results.json").read_text())
        extension=json.loads((HERE/"extension_results.json").read_text())
        self.assertEqual(extension["target_count"],128)
        locked=ext.locked()
        self.assertEqual(len(locked),96)
        for family,body in extension["methods"].items():
            for name,method in body["methods"].items():
                previous=initial["rates"]["nominal"][family]["methods"][name]
                self.assertAlmostEqual(method["threshold"],previous["threshold"],places=12)
                pred=method["predictions"]
                self.assertEqual(len(pred),128)
                self.assertEqual(len({r["sha256"] for r in pred}),128)
                self.assertEqual({r["sha256"] for r in pred if r["condition"] not in ("H-H","F-B")},
                                 {r["sha256"] for r in locked.values()})
                self.assertEqual(Counter(r["condition"] for r in pred),
                                 dict.fromkeys(("H-H","F-B","B-R","R-M","S-W","V-U","K-A","R-U"),16))
                for r in pred:
                    self.assertEqual(r["alarm"],r["score"]>method["threshold"])
                for cls,stats in method["conditions"].items():
                    group=[r for r in pred if r["condition"] in ("H-H",cls)]
                    self.assertEqual(b.metrics([r["truth"] for r in group],
                        [r["alarm"] for r in group],[r["score"] for r in group]),stats["overall"])

    def test_bldc_pairs_and_original_thresholds(self):
        initial=json.loads((HERE/"results.json").read_text())
        result=json.loads((HERE/"bldc_results.json").read_text())
        self.assertEqual(result["classes"],{"Healthy":22,"Bearing":7,"Propeller":14})
        for family,body in result["models"].items():
            for name,m in body["methods"].items():
                self.assertAlmostEqual(m["threshold"],
                    initial["rates"]["nominal"][family]["methods"][name]["threshold"],places=12)
                pred=m["predictions"]
                self.assertEqual(len(pred),43)
                self.assertEqual(len({r["sha256"] for r in pred}),43)
                self.assertEqual(len(m["pairs"]),14)
                self.assertEqual({p["motor"] for p in m["pairs"]},{"M1","M2"})
                self.assertEqual(m["pair_higher"],sum(p["fault_score"]>p["healthy_score"] for p in m["pairs"]))
                self.assertEqual(m["pair_tied"],sum(p["fault_score"]==p["healthy_score"] for p in m["pairs"]))
                self.assertEqual(m["pairs_normal_to_alarm"],sum(
                    not p["healthy_alarm"] and p["fault_alarm"] for p in m["pairs"]))
                for r in pred:
                    self.assertEqual(r["alarm"],r["score"]>m["threshold"])

    def test_journal_window_checks(self):
        class Channel:
            name="test"
            properties={"wf_increment":1/25600}
            def __len__(self):
                return 100000
            def __getitem__(self,key):
                return np.arange(100000,dtype=float)[key]
        ch=Channel()
        win=journal.read_window(ch,100)
        self.assertEqual(win.shape,(51200,))
        self.assertEqual(win[0],100)
        with self.assertRaisesRegex(ValueError,"outside"):
            journal.read_window(ch,60000)
        ch.properties={"wf_increment":1/16000}
        with self.assertRaisesRegex(ValueError,"sample rate"):
            journal.read_window(ch)

    def test_journal_predictions_and_rpm(self):
        p=HERE/"journal_results.json"
        if not p.exists():
            self.skipTest("Journal results not yet generated")
        result=json.loads(p.read_text())
        self.assertEqual((result["original_files"],result["audio_windows"]),(10,20))
        self.assertEqual((result["normal_files"],result["provisional_fault_files"]),(2,8))
        initial=json.loads((HERE/"results.json").read_text())
        for family,body in result["models"].items():
            for method,m in body["methods"].items():
                self.assertAlmostEqual(m["threshold"],
                    initial["rates"]["nominal"][family]["methods"][method]["threshold"],places=12)
                rows=m["predictions"]
                self.assertEqual(len(rows),20)
                self.assertEqual(len({r["member_sha256"] for r in rows}),10)
                for r in rows:
                    self.assertEqual(r["alarm"],r["score"]>m["threshold"])
                    self.assertAlmostEqual(r["error_percent"],
                        100*(r["estimated_rpm"]-r["reference_rpm"])/r["reference_rpm"],places=10)
                for channel,expected in m["by_channel"].items():
                    group=[r for r in rows if r["channel"]==channel]
                    self.assertEqual(b.metrics([r["label_provisional"] for r in group],
                        [r["alarm"] for r in group],[r["score"] for r in group]),expected)

if __name__=="__main__":
    unittest.main()
