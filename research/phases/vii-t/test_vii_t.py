"""Offline regression tests; do not download datasets or access production."""
import unittest
import numpy as np
import run_vii_t as m

class TestVII_T(unittest.TestCase):
    def setUp(self):
        self.a = np.arange(1, 29, dtype=float)
        self.b = np.arange(18, 0, -1, dtype=float)
        self.row = {'features': {'fft':self.a, 'envelope':self.b},
                    'source':'FSTF','label':'healthy','id':1,'speed':600,'name':'test',
                    'sensor':'direct'}
    def test_centered_means(self):
        out = m.get_vector(self.row, 'shape_center')
        self.assertAlmostEqual(np.mean(out[:28]),0,places=9)
        self.assertAlmostEqual(np.mean(out[28:]),0,places=9)
    def test_offset_invariance(self):
        for typ in ['shape_center','shape_z','shape_robust','first_diff','highpass3','highpass5','rank_spectrum','dct_skip3','fft_shape','envelope_shape']:
            other={**self.row,'features':{'fft':self.a+50,'envelope':self.b-17}}
            np.testing.assert_allclose(m.get_vector(self.row,typ),m.get_vector(other,typ),atol=1e-10)
    def test_z_scale_invariance(self):
        alt={**self.row,'features':{'fft':3*self.a,'envelope':3*self.b}}
        np.testing.assert_allclose(m.get_vector(self.row,'shape_z'),m.get_vector(alt,'shape_z'),atol=1e-6)
    def test_frozen_exact_shape(self):
        np.testing.assert_array_equal(m.get_vector(self.row,'frozen_hybrid'),np.r_[self.a,self.b])
    def test_sizes(self):
        expected={'first_diff':44,'dct_skip3':40,'fft_shape':28,'envelope_shape':18}
        for typ in m.METHODS:
            x=m.get_vector(self.row,typ)
            self.assertEqual(len(x),expected.get(typ,46),typ)
    def test_invalid(self):
        self.row['features']['fft'][3]=np.nan
        with self.assertRaises(ValueError):m.get_vector(self.row,'shape_center')
    def test_out_domain_is_rejected(self):
        a=[{**self.row,'vii_t':{'frozen_hybrid':np.array([1.,2.])}}]
        b=[{**self.row,'source':'Ottawa','vii_t':{'frozen_hybrid':np.array([2.,3.])}}]
        with self.assertRaises(ValueError):m.external(a,a,('healthy',))
        with self.assertRaises(ValueError):m.external(a,b,('healthy','inner'))
    def test_deterministic_tiebreak(self):
        cv={typ:{'macro_f1':.5} for typ in m.METHODS}
        self.assertEqual(m.choose_from_source(cv),'frozen_hybrid')
    def test_gateway_remotezip_retry_classification(self):
        # Exercise the classifier without a network-installed remotezip dependency.
        import sys, types
        from unittest.mock import patch
        class FakeRemoteIOError(Exception):
            pass
        fake = types.SimpleNamespace(RemoteIOError=FakeRemoteIOError)
        with patch.dict(sys.modules, {'remotezip':fake}):
            self.assertTrue(m.is_transient_upstream_error(FakeRemoteIOError('502 Server Error: Bad Gateway')))
            self.assertTrue(m.is_transient_upstream_error(FakeRemoteIOError('503 Server Error: Service Unavailable')))
            self.assertFalse(m.is_transient_upstream_error(FakeRemoteIOError('404 Not Found')))
            self.assertFalse(m.is_transient_upstream_error(ValueError('502 Server Error')))
    def test_frozen_hash(self):
        self.assertEqual(m.hashlib.sha256(m.FROZEN_PATH.read_bytes()).hexdigest(),m.FROZEN_SHA256)

if __name__ == '__main__':unittest.main()