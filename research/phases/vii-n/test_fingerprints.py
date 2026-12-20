import unittest
import numpy as np
from benchmark import orders,synth,spectra,physics
class TestFingerprints(unittest.TestCase):
 def test_reference(self): np.testing.assert_allclose(orders(8,.25,0),[3,5,1.875,.375])
 def test_sum(self): self.assertAlmostEqual(sum(orders(9,.3,.2)[:2]),9)
 def test_finite(self):
  f,p,e=spectra(np.zeros(16384)); self.assertTrue(np.isfinite(physics(f,e,25,(8,.25,0))).all())
 def test_reproducible(self):
  np.testing.assert_array_equal(synth(np.random.default_rng(1),25,(8,.25,0),1,True),synth(np.random.default_rng(1),25,(8,.25,0),1,True))
if __name__=='__main__': unittest.main()
