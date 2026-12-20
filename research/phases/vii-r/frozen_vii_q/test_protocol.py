"""Offline protocol checks; intentionally do not treat synthetic fixtures as validation data."""
import unittest
import numpy as np
import run_ottawa as q


class PhaseVIIQTests(unittest.TestCase):
    def test_identity_and_stages(self):
        self.assertEqual(q.physical_identity('I_1_2.mat'), ('I', 1, 2))
        self.assertEqual(q.physical_identity('O_10_1.mat'), ('O', 10, 1))
        self.assertEqual(q.physical_identity('H_20_0.mat'), ('H', 20, 0))
        self.assertEqual(q.physical_identity('B_11_1.mat'), ('B', 11, 1))
        self.assertEqual(q.physical_identity('C_16_2.mat'), ('C', 16, 2))

    def test_reject_wrong_family_or_stage(self):
        for name in ('I_11_1.mat', 'H_1_1.mat', 'B_6_2.mat', 'O_6_0.mat',
                     'I_21_2.mat', 'X_1_2.mat', 'I_1_3.mat'):
            with self.subTest(name=name), self.assertRaises(ValueError):
                q.physical_identity(name)

    def test_bearing_group_is_never_split(self):
        rows=[{'bearing_id':i,'stage':s} for i in range(1,21) for s in range(3)]
        for i in range(1,21):
            train,test=q.split_for_bearing(rows,i)
            self.assertEqual(len(train),57)
            self.assertEqual(len(test),3)
            self.assertTrue(all(r['bearing_id']==i for r in test))
            self.assertTrue(all(r['bearing_id']!=i for r in train))

    def test_features_are_finite(self):
        t=np.arange(q.N)/q.FS
        x=np.sin(2*np.pi*30*t)+.06*np.sin(2*np.pi*610*t)
        d=q.clip_features(x)
        self.assertEqual(set(d),set(q.MODELS))
        self.assertTrue(all(np.isfinite(v).all() for v in d.values()))
        self.assertEqual(d['fft'].shape,(28,))
        self.assertEqual(d['envelope'].shape,(18,))
        self.assertEqual(d['hybrid'].shape,(67,))
        self.assertEqual(d['hybrid_bank'].shape,(67,))

    def test_scale_invariance_of_normalized_spectrum(self):
        t=np.arange(q.N)/q.FS
        x=np.sin(2*np.pi*50*t)+.2*np.sin(2*np.pi*800*t)
        a=q.clip_features(x)
        b=q.clip_features(x*3)
        np.testing.assert_allclose(a['fft'],b['fft'],atol=1e-7,rtol=1e-7)

    def test_loadmatched_excludes_entire_bearings(self):
        # Artificial features are protocol fixtures, not measured acoustic data.
        rows=[]
        for i in range(1,21):
            fam='I' if i<=5 else 'O' if i<=10 else 'B' if i<=15 else 'C'
            for stage in range(3):
                label='H' if stage==0 else fam
                feats={m:np.full(2, i*.02+stage*.18+(0 if label=='H' else ord(fam)*.01))
                       for m in q.MODELS}
                rows.append({'bearing_id':i,'family':label,'stage':stage,
                             'name':f'{label}_{i}_{stage}.mat','feat_10s':feats,'feat_2s':feats})
        out=q.evaluate(rows,'loadmatched','feat_10s')
        self.assertEqual(out['n_specimens'],15)
        self.assertEqual(out['results']['majority']['n'],45)
        self.assertEqual(out['results']['majority']['correct'],15)
        self.assertTrue(all(r['id'] not in {11,12,13,14,15}
                            for r in out['predictions']['hybrid']))

    def test_unknown_family_trial_uses_physically_excluded_families(self):
        rows=[]
        for bid in range(1,21):
            fault='I' if bid<=5 else 'O' if bid<=10 else 'B' if bid<=15 else 'C'
            for stage in (0,1,2):
                family='H' if stage==0 else fault
                feats={name:np.array([bid/100, stage/10, ord(fault)/100])
                       for name in q.MODELS}
                rows.append({'name':f'{family}_{bid}_{stage}.mat', 'bearing_id':bid,
                             'family':family, 'stage':stage, 'feat_10s':feats})
        output,detail=q.unknown_family_trials(rows)
        self.assertEqual(set(output),{'fft','hybrid_no_rpm','hybrid'})
        self.assertEqual(len(detail),180)  # 3 models × 4 unknown groups × 15 records
        for model,trials in output.items():
            for held,trial in trials.items():
                self.assertEqual(trial['training_specimens'],15)
                self.assertEqual(trial['calibration_records'],45)
                self.assertEqual(trial['unknown_total'],10)
                self.assertEqual(trial['healthy_total'],5)

    def test_reject_insufficient_signal(self):
        with self.assertRaises(ValueError):
            q.clip_features(np.zeros(q.N-1))


if __name__=='__main__':
    unittest.main()
