"""Offline, synthetic protocol regression checks. NOT empirical validation."""
import unittest
import numpy as np
import run_vii_r as r


def fixture():
    output=[]
    for bid in range(1,21):
        fault='I' if bid<=5 else 'O' if bid<=10 else 'B' if bid<=15 else 'C'
        for stage in range(3):
            fam='H' if stage==0 else fault
            labelbase={'H':0.,'I':1.,'O':2.,'B':3.,'C':4.}[fam]
            rng=np.random.default_rng(bid*10+stage)
            fv=np.r_[labelbase+0.025*bid,stage*0.05,rng.standard_normal(4)*.001]
            d={'fft':fv,'envelope':fv, 'hybrid_no_rpm':fv,
               'hybrid':fv,'hybrid_bank':fv}
            output.append({'bearing_id':bid,'name':f'{fam}_{bid}_{stage}.mat',
             'family':fam,'stage':stage,'metadata_load': float('nan'),
             'metadata_rpm':float('nan'),'feat_10s':d,'feat_2s':d,
             'clean2':d,'noisy20':d,'noisy10':d})
    return output


class Tests(unittest.TestCase):
    def test_frozen_identity(self):
        self.assertEqual(r.q.DOI, '10.17632/y2px5tg92h.5')
        self.assertEqual(r.q.SENSOR_COLUMN,1)
        self.assertEqual(r.q.physical_identity('B_11_2.mat'),('B',11,2))

    def test_group_split(self):
        for held in range(1,21):
            train,test=r.q.split_for_bearing(fixture(),held)
            self.assertEqual(len(train),57)
            self.assertEqual(len(test),3)
            self.assertFalse({x['bearing_id'] for x in train}&{x['bearing_id'] for x in test})

    def test_clf_dimensions_and_labels(self):
        m=r.clf(np.array([[0,1],[1,0],[.1,.9],[.9,.1]]),['healthy','fault','healthy','fault'])
        self.assertEqual(m.predict([[0,1]])[0],'healthy')

    def test_novelty_modes(self):
        ref=np.array([[0.,0.],[.2,0.],[4.,0.],[4.2,0.]])
        query=np.array([[.1,0.],[20.,0.]])
        labels=['A','A','B','B']
        for mode in r.NOVELTIES:
            scores=r.novelty_distance(ref,query,labels,mode)
            self.assertEqual(len(scores),2)
            self.assertTrue(np.isfinite(scores).all())
        self.assertGreater(r.novelty_distance(ref,query,labels,'knn')[1],
                           r.novelty_distance(ref,query,labels,'knn')[0])

    def test_two_stage_has_complete_disjoint_predictions(self):
        metrics,details=r.evaluate_two_stage(fixture(),'all','hybrid')
        self.assertEqual(len(details),60)
        self.assertEqual(metrics['direct']['n'],60)
        self.assertEqual(metrics['gate']['n'],60)
        self.assertEqual({v['bearing_id'] for v in details},set(range(1,21)))

    def test_matched_load_drops_entire_specimens(self):
        _,details=r.evaluate_two_stage(fixture(),'loadmatched','hybrid')
        self.assertEqual(len(details),45)
        self.assertFalse({x['bearing_id'] for x in details}&set(range(11,16)))

    def test_unknown_holdout_has_disjoint_family_groups(self):
        results,pred=r.evaluate_unknown(fixture(),'fft','centroid')
        self.assertEqual(set(results),{'I','O','B','C'})
        self.assertEqual(len(pred),60)
        for fam,values in results.items():
            self.assertEqual(values['unknown_total'],10)
            self.assertEqual(values['known_calibration_total'],30)
            self.assertEqual(sum(x['unseen_fault']==fam and x['stage']>0 for x in pred),10)

    def test_features_never_require_operating_metadata(self):
        a=fixture()
        m1,_=r.evaluate_two_stage(a,'all','hybrid')
        for x in a:
            x['metadata_rpm']=123456789.
            x['metadata_load']=-9999999.
        m2,_=r.evaluate_two_stage(a,'all','hybrid')
        self.assertEqual(m1,m2)

    def test_quality_proxy(self):
        self.assertAlmostEqual(r.spectral_flatness_proxy({'fft':np.zeros(28)}),1.)
        self.assertGreater(r.spectral_flatness_proxy({'fft':np.zeros(28)}),
                           r.spectral_flatness_proxy({'fft':np.arange(-14,14)}))

    def test_quality_abstention_never_reports_rejection_as_classification(self):
        metrics,_=r.quality_trial(fixture(),'hybrid','clean2')
        self.assertEqual(metrics['coverage']+metrics['abstained'],60)
        self.assertLessEqual(metrics['correct_accept'],metrics['coverage'])


if __name__=='__main__':
    unittest.main()
