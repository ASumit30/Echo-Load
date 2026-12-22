"""Offline checks for provenance, splits, and agreement with published predictions."""
from collections import Counter
import json
from pathlib import Path
import unittest
import numpy as np

import matched as a
import mcad
import position

HERE = Path(__file__).resolve().parent


def read(name):
    return json.loads((HERE/(name+'.json')).read_text())


class Checks(unittest.TestCase):
    def test_catalog(self):
        original = a.manifest()['mcad']['dataset_inventory'][0]['first'][0]
        result = read('mcad_result')
        for k in ('filename','bytes','sha256'):
            self.assertEqual(original[k],result[k])
        self.assertEqual(result['sha256'],mcad.SHA)
        self.assertEqual(result['fs_hz']*600,result['samples_per_channel'])
        self.assertEqual([r['unit'] for r in result['channels']],['V','Pa','Pa'])
        self.assertEqual(len({r['sha256_float32_le'] for r in result['channels']}),3)

    def test_non_audio(self):
        with self.assertRaises(ValueError):
            mcad.verify(b'<html>access denied</html>')

    def test_grid(self):
        rows = read('position_manifest')
        coverage = []
        for tr,te in position.folds(rows):
            self.assertEqual((len(tr),len(te)),(14,2))
            for k in ('element','bin','sha256'):
                self.assertTrue({rows[i][k] for i in tr}.isdisjoint(rows[i][k] for i in te))
            self.assertEqual({rows[i]['position'] for i in te},set(position.POSITIONS))
            coverage.extend(te)
        self.assertEqual(sorted(coverage),list(range(32)))

    def test_missing_and_duplicate(self):
        rows = read('position_manifest')
        with self.assertRaises(ValueError):
            list(position.folds(rows[:-1]))
        rows[-1]['sha256'] = rows[0]['sha256']
        with self.assertRaises(ValueError):
            list(position.folds(rows))

    def test_position(self):
        rows = read('position_manifest')
        for r in read('position_result').values():
            truth = [x['position'] for x in rows]
            pred = [r['predictions'][x['name']] for x in rows]
            self.assertEqual(position.confusion_matrix(truth,pred,labels=r['order']).tolist(),r['confusion'])
            self.assertEqual(np.trace(r['confusion']),r['correct'])
            self.assertEqual(r['correct'],16)
            self.assertEqual(sum(r['pairs_with_0_1_2_correct']),16)

    def test_ahu_groups(self):
        m = a.manifest()['ahu']
        for k in ('manifest_dm','manifest_pm'):
            rows = [r for r in m[k] if r['label']!='healthy']
            for tr,te in a.w.specimen_splits(rows):
                self.assertEqual((len(tr),len(te)),(24,3))
                self.assertTrue({r['specimen'] for r in tr}.isdisjoint(r['specimen'] for r in te))
                self.assertEqual({r['rpm'] for r in te},{600,900,1200})

    def test_same_microphone_rejected(self):
        rows = [dict(r,mode='DM') for r in a.manifest()['ahu']['manifest_dm'] if r['label']!='healthy']
        with self.assertRaisesRegex(ValueError,'cross-microphone'):
            a.cross_microphone(rows,rows,'frozen_hybrid')

    def test_paired_predictions(self):
        ref = a.manifest()
        for method,item in read('matched_result')['methods'].items():
            self.assertEqual(item['source_sha256'],a.w.SOURCE_TRAIN_HASHES[method])
            for mode in ('DM','PM'):
                m = item[mode]
                rows = m['paired']
                self.assertEqual(Counter(r['truth'] for r in rows),dict.fromkeys(a.w.CLASSES3,9))
                old = a.keyed(ref['results'][f'AHU_{mode}_source_trained_external'][method]['predictions'])
                self.assertEqual({f:t for f,t in old.items() if t[0]!='healthy'},
                                 {r['filename']:(r['truth'],r['external4']) for r in rows})
                for name in ('external3','within3','cross_mic3'):
                    self.assertEqual(m[name],a.w.measure([r['truth'] for r in rows],
                                                         [r[name] for r in rows],a.w.CLASSES3))
                self.assertEqual(m['external4_all']['confusion'][0][0],0)

    def test_prediction_integrity(self):
        row = dict(filename='x',truth='ball',pred='outer')
        with self.assertRaises(ValueError):
            a.compare([row],[dict(row,pred='ball')])
        with self.assertRaises(ValueError):
            a.keyed([row,row])


if __name__ == '__main__':
    unittest.main()
