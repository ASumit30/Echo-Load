import unittest
from pathlib import Path
import numpy as np
import experiment as e
import csv
import hashlib

class ExperimentTests(unittest.TestCase):
    def test_formula(self):
        v=e.bearing_frequencies(1800,8,8,40,0)
        self.assertAlmostEqual(v["bpfo"],96)
        self.assertAlmostEqual(v["bpfi"],144)
        self.assertAlmostEqual(v["ftf"],12)
        self.assertAlmostEqual(v["bsf"],72)
        with self.assertRaises(ValueError):
            e.bearing_frequencies(0,8,8,40)
        with self.assertRaises(ValueError):
            e.bearing_frequencies(1800,8,40,40)

    def test_features_frozen_equivalence(self):
        rng=np.random.default_rng(66)
        for fs in (42000,44100):
            x=rng.normal(size=fs*2)
            got=e.extract(x,fs,1800)
            frozen=e.base.feature_extract(x,fs)
            np.testing.assert_allclose(got["hybrid"],frozen["hybrid"],rtol=1e-12,atol=1e-12)
            np.testing.assert_allclose(got["envelope"],
                (frozen["envelope"]-np.mean(frozen["envelope"]))/(np.std(frozen["envelope"])+1e-6),
                rtol=1e-12,atol=1e-12)
            self.assertEqual(got["fusion"].shape,(70,))
        x=rng.normal(size=40000)
        got=e.extract(x,20000,900)
        full=np.pad(x,(0,460000))
        np.testing.assert_allclose(got["hybrid"],e.ahu.features_from_signal(full,20000)["hybrid"],
                                   rtol=1e-12,atol=1e-12)

    def test_rpm_does_not_enter_acoustic_models(self):
        x=np.random.default_rng(8).normal(size=40000)
        a=e.extract(x,20000,600)
        b=e.extract(x,20000,1200)
        np.testing.assert_array_equal(a["hybrid"],b["hybrid"])
        np.testing.assert_array_equal(a["envelope"],b["envelope"])
        self.assertFalse(np.array_equal(a["order"],b["order"]))

    def test_invalid_recording(self):
        with self.assertRaises(ValueError):
            e.extract(np.zeros(10),20000,1200)
        x=np.zeros(40000)
        x[10]=np.nan
        with self.assertRaises(ValueError):
            e.extract(x,20000,1200)
        with self.assertRaises(ValueError):
            e.extract(np.zeros(40000),20000,0)

    def test_metrics(self):
        m=e.score(["normal","normal","inner","outer"],["inner","normal","inner","normal"])
        self.assertEqual(m["healthy_false_alarms"],1)
        self.assertEqual(m["confusion"],[[1,1,0],[0,1,0],[1,0,0]])
        self.assertEqual(m["healthy_count"],2)

    def test_real_mcad_against_vii_y_channel_hash(self):
        cache=Path("private-vii-z")
        with (e.HERE.parent/"vii-y/snapshot/registry.csv").open() as f:
            row=next(r for r in csv.DictReader(f)
                     if r["path"]=="nm1000r-0-32Khz.1.bkc")
        if not (cache/"mcad"/row["path"]).exists():
            self.skipTest("MCAD original not present")
        x,fs=e.raw(row,cache,None)
        import decode
        source={"filename":row["path"],"chunk":1,"bytes":(cache/"mcad"/row["path"]).stat().st_size,
                "sha256":row["sha256"]}
        full=decode.decode(cache/"mcad"/row["path"],source)
        with (e.HERE.parent/"vii-y/snapshot/channels.csv").open() as f:
            expected=[r for r in csv.DictReader(f) if r["file"]==row["path"]]
        self.assertEqual([r["sha256_float32_le"] for r in full],
                         [r["sha256_float32_le"] for r in expected])
        self.assertEqual((fs,len(x)),(32768,65536))
        self.assertEqual(len(hashlib.sha256(x.tobytes()).hexdigest()),64)

if __name__=="__main__":
    unittest.main()
