import unittest
import numpy as np
from calibration import *

class Regression(unittest.TestCase):
    def test_frozen_saturation(self):
        r=np.arange(12.); c=frozen(r,np.arange(12.)+12); t=frozen(r,[24,100]);
        self.assertTrue(np.allclose(c,np.log(13)));self.assertTrue(np.all(c==t[0]));self.assertFalse(np.any(t>c.max()))
    def test_candidates_cross_ceiling(self):
        r=np.arange(12.);c=np.arange(12.)+12
        for fn in [extended_rank,robust_log]:
            cal=fn(r,c);t=fn(r,[24,100]);self.assertTrue(np.all(t>cal.max()));self.assertGreater(t[1],t[0])
    def test_finite_sample_resolution(self):
        self.assertTrue(np.isinf(conformal_cutoff(np.arange(12),.05)))
        self.assertEqual(conformal_cutoff(np.arange(19),.05),18)
        self.assertEqual(conformal_cutoff(np.arange(12),.10),11)
    def test_pvalue_equivalence_and_ties(self):
        c=[1,2,2,3];x=np.array([0,2,3,4]);
        for alpha in [.05,.2,.4,.8]:
            np.testing.assert_array_equal(x>conformal_cutoff(c,alpha),p_values(c,x)<=alpha)
    def test_constant_ref(self):
        for fn in [extended_rank,robust_log]:
            s=fn([2]*12,[2,3,5]);self.assertTrue(np.isfinite(s).all());self.assertTrue(np.all(np.diff(s)>0))
    def test_extended_rank_preserves_lower(self):
        r=np.arange(12.);x=np.linspace(0,11,101);np.testing.assert_array_equal(extended_rank(r,x),frozen(r,x))
    def test_bad_inputs(self):
        for fn in [frozen,extended_rank,robust_log]:
            for r in [[],[float('nan')],[float('inf')]]:
                with self.assertRaises(ValueError):fn(r,[1])
        with self.assertRaises(ValueError):robust_log([1],[-1])
        with self.assertRaises(ValueError):conformal_cutoff([1],0)
    def test_no_batch_dependence(self):
        for fn in [frozen,extended_rank,robust_log]:
            self.assertEqual(fn([1,2,3],[4])[0],fn([1,2,3],[4,100])[0])
if __name__=='__main__':unittest.main()
