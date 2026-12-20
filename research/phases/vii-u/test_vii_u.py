#!/usr/bin/env python3
"""Offline contract/regression checks. No network or third-party raw data required."""
import unittest
from pathlib import Path
from types import SimpleNamespace
import numpy as np
import run_vii_u as u


class SelectionTests(unittest.TestCase):
    def setUp(self):
        self.members = {'normal':[], 'underhang':[]}
        for group,(prefix,archive,_) in u.GROUPS.items():
            for target in u.BINS_RPM:
                self.members[archive].append(SimpleNamespace(
                    filename=prefix+('%g'%(target/60))+'.csv',file_size=18000000))

    def test_32_unique_samples(self):
        selected=u.choose_by_frozen_bins(self.members)
        self.assertEqual(len(selected),32)
        self.assertEqual(len(set(r['path'] for r in selected)),32)
        self.assertEqual([r['target_rpm'] for r in selected[:8]],list(u.BINS_RPM))
        self.assertEqual([r['mapped_class'] for r in selected[8:16]],['inner']*8)

    def test_missing_frozen_bin_fails(self):
        self.members['underhang']=[x for x in self.members['underhang']
            if x.filename!='underhang/cage_fault/0g/15.csv']
        with self.assertRaises(ValueError):u.choose_by_frozen_bins(self.members)

    def test_tie_break_lexical(self):
        self.members['normal'] += [SimpleNamespace(filename='normal/14.999.csv',file_size=12)]
        r=u.choose_by_frozen_bins(self.members)
        self.assertEqual(r[0]['path'],'normal/15.csv')


class PhysicsSignalTests(unittest.TestCase):
    def setUp(self):
        self.x=np.sin(2*np.pi*500*np.arange(100000)/50000)
        self.feature=u.features_50khz(self.x)

    def test_resampling_and_sizes(self):
        self.assertEqual(self.feature['fft'].shape,(28,))
        self.assertEqual(self.feature['envelope'].shape,(18,))
        self.assertEqual(self.feature['hybrid'].shape,(46,))

    def test_finite(self):
        self.assertTrue(all(np.isfinite(v).all() for v in self.feature.values()))

    def test_invalid_audio_rejected(self):
        for x in [self.x[:-1],np.r_[self.x[:-1],np.nan]]:
            with self.assertRaises(ValueError):u.features_50khz(x)

    def test_two_preregistered_vectors_only(self):
        self.assertEqual(u.vector(self.feature,'frozen_hybrid').shape,(46,))
        v=u.vector(self.feature,'envelope_shape')
        self.assertEqual(v.shape,(18,))
        self.assertLess(abs(float(v.mean())),1e-8)
        with self.assertRaises(ValueError):u.vector(self.feature,'new_tuned_method')

    def test_features_exclude_filename_and_speed(self):
        row1={'features':self.feature,'path':'inner.csv','target_rpm':900}
        row2={'features':self.feature,'path':'outer.csv','target_rpm':3000}
        for mode in u.MODES:
            np.testing.assert_array_equal(u.vector(row1['features'],mode),u.vector(row2['features'],mode))


if __name__=='__main__':unittest.main()
