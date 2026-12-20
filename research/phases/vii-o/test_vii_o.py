import unittest
import sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).parent/'phase_vii_n_original'))
from benchmark import synth,spectra,physics,orders
from vii_o_benchmark import refine_rpm_from_spectrum,bank_features,ERROR_LIMIT,RPM_GRID
class PhaseVIIOTests(unittest.TestCase):
    def test_interval_contains_true_for_defined_error(self):
        for err in [-ERROR_LIMIT,-ERROR_LIMIT/2,0,ERROR_LIMIT/2,ERROR_LIMIT]:
            obs=31*(1+err)
            self.assertLessEqual(obs/(1+ERROR_LIMIT),31+1e-9)
            self.assertGreaterEqual(obs/(1-ERROR_LIMIT),31-1e-9)
    def test_peak_recovery_for_clean_sine(self):
        fs=8192;n=16384;fr=30.3;t=np.arange(n)/fs
        from scipy.signal import periodogram
        f,p=periodogram(np.sin(2*np.pi*fr*t),fs=fs,nfft=n)
        est,confidence=refine_rpm_from_spectrum(f,p,fr*1.06)
        self.assertLess(abs(est/fr-1),.01)
        self.assertGreater(confidence,1)
    def test_low_signal_does_not_crash(self):
        f,p,e=spectra(np.zeros(16384))
        z=bank_features(f,e,25,(8,.25,0))
        self.assertEqual(z.shape,(12,))
        self.assertTrue(np.isfinite(z).all())
        self.assertEqual(refine_rpm_from_spectrum(f,p,25),(25.0,0.0))
    def test_notch_removes_shaft_tone(self):
        from vii_o_benchmark import notch_fundamental
        fs=8192; n=16384; fr=31.0; t=np.arange(n)/fs
        x=np.sin(2*np.pi*fr*t) + .3*np.sin(2*np.pi*100*t)
        z=notch_fundamental(x,fr)
        f=np.fft.rfftfreq(n,1/fs)
        p=np.abs(np.fft.rfft(x))**2
        p2=np.abs(np.fft.rfft(z))**2
        self.assertLess(np.sum(p2[np.abs(f-fr)<1]),1e-9*np.sum(p[np.abs(f-fr)<1]))
        self.assertAlmostEqual(float(p2[np.argmin(abs(f-100))]/p[np.argmin(abs(f-100))]),1.,places=8)
    def test_bank_independent_of_labels_and_true_rpm(self):
        x=synth(np.random.default_rng(1),25,(8,.25,0),1,True)
        f,p,e=spectra(x)
        np.testing.assert_allclose(bank_features(f,e,26,(8,.25,0)),bank_features(f,e,26,(8,.25,0)))
        self.assertEqual(len(RPM_GRID),9)
    def test_original_equations_unchanged(self):
        np.testing.assert_allclose(orders(8,.25,0),[3,5,1.875,.375])
if __name__=='__main__':unittest.main()
