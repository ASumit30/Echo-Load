"""Offline invariants for the released registry. No external data required."""
from collections import Counter
import json
import unittest
from registry import HERE, load, validate, verify, summarize

SNAP = HERE/'snapshot'


class RegistryTests(unittest.TestCase):
    def setUp(self):
        self.rows = load(SNAP/'registry.csv')
        self.channels = load(SNAP/'channels.csv')
        self.lock = load(SNAP/'reserve.csv')

    def first(self, source):
        return next(r for r in self.rows if r['source']==source)

    def test_digests(self):
        self.assertEqual(verify(SNAP)['registry'],849)

    def test_duplicate(self):
        self.rows[1]['sha256'] = self.rows[0]['sha256']
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_lab_leak(self):
        self.first('MCAD')['lab'] = 'AHU'
        with self.assertRaisesRegex(ValueError,'Partition leak'):
            validate(self.rows)

    def test_held_bearing(self):
        self.first('Ottawa')['partition'] = 'validation'
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_channel_pair(self):
        r = self.first('AHU')
        r['session'] += '-broken'
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_run_split(self):
        self.first('MCAD')['session'] = 'another'
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_catalog_promotion(self):
        r = next(r for r in self.rows if r['verification']=='catalog_only')
        r['verification'] = 'decoded'
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_disputed(self):
        rows = [r for r in self.rows if r['detail']=='cage_fault']
        self.assertEqual(len(rows),8)
        rows[0]['element']='inner'
        with self.assertRaises(ValueError):
            validate(self.rows)

    def test_reserve_overlap(self):
        self.lock[0]['sha256']=self.rows[0]['sha256']
        with self.assertRaisesRegex(ValueError,'Reserve overlap'):
            summarize(self.rows,self.channels,self.lock)

    def test_mc_channels(self):
        expected = json.loads((HERE.parent/'vii-x/mcad_result.json').read_text())
        actual = [r['sha256_float32_le'] for r in self.channels if r['file']==expected['filename']]
        self.assertEqual(actual,[r['sha256_float32_le'] for r in expected['channels']])
        with self.assertRaises(ValueError):
            summarize(self.rows,self.channels[:-1],self.lock)

    def test_ottawa_load(self):
        ott = [r for r in self.rows if r['source']=='Ottawa']
        self.assertEqual(Counter(float(r['load']) for r in ott),{400:50,0:10})
        self.assertTrue(all(not r['target3'] for r in ott if r['element']=='ball'))

    def test_origins(self):
        self.assertEqual(sum(r['lineage']=='U+X' for r in self.rows),16)
        self.assertEqual(sum(r['lineage']=='III+K' for r in self.rows),256)
        self.assertEqual(len({r['filename'] for r in self.lock}),168)

    def test_ineligible(self):
        self.first('DCASE')['target3']='inner'
        with self.assertRaises(ValueError):
            validate(self.rows)


if __name__=='__main__':
    unittest.main()
