import unittest
import numpy as np
from benchmark_fstf import CLASSES, FS, extract, metadata, orderstats, logbands

class TestProtocol(unittest.TestCase):
    def test_label_and_sensor(self):
        path="x/Datasets 2- Data acquisition without using the stethoscope/Case 2 - Outer race fault/2-Outer-600rpm-ws.mat"
        self.assertEqual(metadata(path),("direct", "outer", 600))
    def test_same_nominal_speed_across_classes(self):
        for i in range(1,7):
            name=f"Datasets 1- Data acquisition using the stethoscope/Case {i} - X/First speed - 648 rpm.mat"
            self.assertEqual(metadata(name)[2],600)
    def test_equal_duration(self):
        x=np.random.default_rng(7).normal(size=2*FS+800)
        a,_=extract(x,600)
        b,_=extract(x[:2*FS],600)
        self.assertTrue(all(np.allclose(a[k],b[k]) for k in a))
    def test_silence_features_finite(self):
        a,_=extract(np.zeros(2*FS),1200)
        self.assertTrue(all(np.isfinite(a[k]).all() for k in a))
    def test_short_record_refusal(self):
        with self.assertRaises(ValueError):extract(np.zeros(FS),600)
    def test_full_class_set(self):
        self.assertEqual(len(CLASSES),6)

if __name__ == '__main__': unittest.main()
