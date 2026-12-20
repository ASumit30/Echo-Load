import sys
import tempfile
import unittest
from pathlib import Path

import numpy as np
from scipy.io import savemat
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import run_ahu as b


class AhuContractTests(unittest.TestCase):
    def test_parse_healthy(self):
        v = b.parse_ahu_path('Raw data/DM/Healthy/DM_L05_r900_N.mat')
        self.assertEqual((v['specimen'],v['label'],v['rpm']), ('healthy_ref','healthy',900))

    def test_parse_ball(self):
        v = b.parse_ahu_path('Raw data/DM/ball/crack/DM_L05_r1200_B02.mat')
        self.assertEqual((v['specimen'],v['mechanism'],v['label']), ('B02','crack','ball'))

    def test_parse_inner(self):
        v = b.parse_ahu_path('Raw data/PM/inner ring/wear/PM_L05_r600_IR03.mat')
        self.assertEqual((v['specimen'],v['label'],v['mode']), ('IR03','inner','PM'))

    def test_parse_outer(self):
        v = b.parse_ahu_path('Raw data/DM/outer ring/pitting/DM_L05_r900_OR01.mat')
        self.assertEqual((v['specimen'],v['mechanism']), ('OR01','pitting'))

    def test_disallow_label_folder_conflict(self):
        with self.assertRaises(ValueError):
            b.parse_ahu_path('Raw data/DM/outer ring/pitting/DM_L05_r600_B01.mat')

    def test_disallow_unknown_speed(self):
        with self.assertRaises(ValueError):
            b.parse_ahu_path('Raw data/DM/Healthy/DM_L05_r700_N.mat')

    def test_disallow_sensor_mode_mismatch(self):
        with self.assertRaises(ValueError):
            b.parse_ahu_path('Raw data/DM/Healthy/PM_L05_r600_N.mat')

    def test_disallow_unlabeled_folder(self):
        with self.assertRaises(ValueError):
            b.parse_ahu_path('Raw data/DM/gearbox/crack/DM_L05_r900_B02.mat')

    def test_feature_shapes_finite(self):
        t=np.arange(500000)/20000.0
        wave=np.sin(2*np.pi*750*t)
        features=b.features_from_signal(wave,20000)
        self.assertEqual((len(features['fft']),len(features['envelope']),len(features['hybrid'])),(28,18,46))
        self.assertTrue(np.isfinite(features['hybrid']).all())

    def test_wave_duration_guard(self):
        with self.assertRaises(ValueError):
            b.features_from_signal(np.zeros(1000),20000)

    def test_wave_frequency_guard(self):
        with self.assertRaises(ValueError):
            b.features_from_signal(np.zeros(500000),44100)

    def test_wave_nonfinite_guard(self):
        z=np.zeros(500000);z[11]=np.nan
        with self.assertRaises(ValueError):
            b.features_from_signal(z,20000)

    def test_feature_vector_shapes(self):
        f={'hybrid':np.arange(46,dtype=float),'envelope':np.arange(18,dtype=float)}
        self.assertEqual(b.feature_vector(f,'frozen_hybrid').shape,(46,))
        self.assertEqual(b.feature_vector(f,'envelope_shape').shape,(18,))

    def test_feature_vector_zerovar(self):
        f={'envelope':np.zeros(18)}
        self.assertTrue(np.isfinite(b.feature_vector(f,'envelope_shape')).all())

    def test_strict_sha_mismatch(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'valid.mat'
            savemat(p,{'Datas':np.zeros(500000), 'fs':20000})
            with self.assertRaises(ValueError):
                b.read_mat(p,'0'*64)

    def test_actual_mat_roundtrip(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'valid.mat'
            savemat(p,{'Datas':np.zeros(500000), 'fs':20000})
            f,h=b.read_mat(p,b.sha256(p.read_bytes()))
            self.assertEqual(len(f['hybrid']),46)
            self.assertEqual(len(h),64)

    def test_lobo_group_nonoverlap(self):
        rows=[{'specimen':s,'rpm':rpm} for s in ('IR01','IR02','OR01','OR02','B01','B02') for rpm in (600,900,1200)]
        folds=list(b.specimen_splits(rows))
        self.assertEqual(len(folds),6)
        for train,test in folds:
            self.assertEqual(len(train),15)
            self.assertEqual(len(test),3)
            self.assertFalse({r['specimen'] for r in train}&{r['specimen'] for r in test})

    def test_lobo_group_repeated_measure(self):
        rows=[{'specimen':'B01','rpm':600},{'specimen':'B01','rpm':900},{'specimen':'IR01','rpm':600}]
        folds=list(b.specimen_splits(rows))
        self.assertEqual(sorted(len(test) for _,test in folds),[1,2])

    def test_lobo_reject_incomplete(self):
        with self.assertRaises(ValueError):
            b.eval_lobo([{'specimen':'B01','label':'ball'}])

    def test_measure_correct_convention(self):
        r=b.measure(['ball','inner','outer'],['ball','inner','inner'],b.CLASSES3)
        self.assertEqual(r['correct'],2)
        self.assertEqual(r['confusion'],[[1,0,0],[0,1,0],[0,1,0]])

    def test_pinned_source_hash_guard(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'wrong.py';p.write_text('print(1)')
            with self.assertRaises(ValueError):b.load_pinned_source(p)


if __name__=='__main__': unittest.main()
