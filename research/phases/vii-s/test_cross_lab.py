import unittest
import numpy as np
from run_cross_lab import feature_extract, evaluate_external, ood_check, CLASSES

class CrossLabTests(unittest.TestCase):
    def test_16k_resampling_and_finite_features(self):
        for fs in (42000,44100):
            t=np.arange(2*fs)/fs
            vec=feature_extract(.5*np.sin(2*np.pi*300*t),fs)
            self.assertEqual(len(vec['fft']),28)
            self.assertEqual(len(vec['envelope']),18)
            self.assertEqual(len(vec['hybrid']),46)
            self.assertEqual(len(vec['cepstral']),13)
            self.assertTrue(all(np.isfinite(v).all() for v in vec.values()))
    def test_short_input_rejected(self):
        with self.assertRaises(ValueError):feature_extract(np.zeros(100),42000)
    def test_nonfinite_input_rejected(self):
        x=np.zeros(84000);x[2]=np.nan
        with self.assertRaises(ValueError):feature_extract(x,42000)
    def test_external_source_guard(self):
        vec=feature_extract(np.sin(np.arange(84000)/42000*100),42000)
        rows=[{'source':'Ottawa','label':'healthy','features':vec,'name':'a','speed':1800,'sensor':'mic'}]
        with self.assertRaises(ValueError):evaluate_external(rows,rows)
    def test_ood_group_leaveout(self):
        a=[];b=[]
        for n in range(4):
            row={'source':'FSTF','name':str(n),'label':'healthy','speed':[600,1200][n%2],
                 'features':{'fft':np.array([float(n),float(n*n)])}}
            a.append(row)
            b.append({**row,'source':'Ottawa','features':{'fft':np.array([100.,100.])}})
        v=ood_check(a,b,'fft','fstf_speed')
        self.assertEqual(v['n'],4)
        self.assertEqual(v['reject_n'],4)
    def test_two_seconds_exact(self):
        result=feature_extract(np.zeros(84000+500),42000)
        self.assertTrue(np.isfinite(result['rms']).all())

if __name__=='__main__':unittest.main()