"""Only synthetic test fixtures; no generated samples represent real machine faults."""
import copy
import hashlib
import json
from pathlib import Path
import tempfile
import unittest

import numpy as np
from scipy.io import wavfile

from echo_vii_v.qa import (audit_manifest, check_record, estimate_tach_rpm,
                           safe_path, sha256_file, validate_acquisition, validate_specimen)
from echo_vii_v.plan import plan
from echo_vii_v.splits import make_splits


class TestAcquisitionQA(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory(prefix="echo_vii_v_SYNTHETIC_ONLY_")
        cls.root = Path(cls.tmp.name)
        (cls.root / "records").mkdir()
        (cls.root / "evidence").mkdir()
        (cls.root / "evidence/synthetic.txt").write_text("SYNTHETIC UNIT TEST - NOT AN INSPECTION\n")
        cls.fs = 48000
        t = np.arange(10 * cls.fs, dtype=np.float64) / cls.fs
        pulse = ((t * 15) % 1 < 0.07).astype(float) * .80
        cls.samples = np.stack([.22*np.sin(2*np.pi*300*t)+.01*np.sin(2*np.pi*510*t),
                                .10*np.sin(2*np.pi*200*t), pulse], axis=1).astype(np.float32)
        cls.wav = cls.root / "records/example.wav"
        wavfile.write(cls.wav, cls.fs, cls.samples)
        cls.aq = {"sample_clock":"hardware_shared","simultaneous_sampling":True,
                  "channel_order":["microphone","accelerometer","tachometer"],
                  "sample_rate_hz":48000,"pulses_per_rev":1,
                  "device_model":"FAKE TEST DEVICE","device_serial":"SYNTHETIC", "signal_conditioner":"SYNTHETIC",
                  "mic_model":"SYNTHETIC", "accel_model":"SYNTHETIC", "tach_model":"SYNTHETIC",
                  "calibration_reference":"SYNTHETIC"}
        cls.row = {"record_id":"SYNTHETIC_R1", "specimen_id":"SYNTHETIC_SPECIMEN_1",
                   "session_id":"SYNTHETIC_SESSION", "operator_id":"synthetic_op",
                   "capture_utc":"2026-12-21T00:00:00Z", "repeat_index":1,
                   "rpm_target":900,"load_n":0,"mic_distance_mm":200,"mic_angle_deg":90,
                   "wav_path":"records/example.wav", "wav_sha256":sha256_file(cls.wav)}
        cls.specimens = []
        for label in sorted(["healthy", "inner_race", "outer_race", "rolling_element"]):
            for i in range(3):
                cls.specimens.append({"specimen_id":f"{label}-{i}","fault_label":label,
                                     "bearing_model":"SYNTHETIC","bearing_serial":f"synthetic-{i}",
                                     "verification_method":"SYNTHETIC_ONLY","inspection_by":"synthetic_a",
                                     "verified_by":"synthetic_b","verification_status":"independently_verified",
                                     "evidence_path":"evidence/synthetic.txt", "evidence_sha256":sha256_file(cls.root/"evidence/synthetic.txt")})

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_01_tach_correct_speed(self):
        r = estimate_tach_rpm(self.samples[:, 2], self.fs, 1)
        self.assertAlmostEqual(r['rpm'], 900, delta=1)
        self.assertGreater(r['edge_count'], 100)
        self.assertLess(r['interval_cv'], .02)

    def test_02_tach_missing_edges(self):
        with self.assertRaises(ValueError):
            estimate_tach_rpm(np.zeros(self.fs), self.fs, 1)

    def test_03_tach_pulses_per_rev(self):
        r = estimate_tach_rpm(self.samples[:, 2], self.fs, 2)
        self.assertAlmostEqual(r['rpm'], 450, delta=1)

    def test_04_safe_local_path(self):
        self.assertEqual(safe_path(self.root,'records/example.wav'),self.wav)

    def test_05_reject_parent_escape(self):
        with self.assertRaises(ValueError): safe_path(self.root,'../elsewhere.wav')

    def test_06_reject_absolute_path(self):
        with self.assertRaises(ValueError): safe_path(self.root,str(self.wav))

    def test_07_verify_wav_integrity_and_conditions(self):
        details, findings = check_record(self.root,self.row,self.aq)
        self.assertEqual([f for f in findings if f['severity']=='error'],[])
        self.assertAlmostEqual(details['tach']['rpm'],900,delta=1)
        self.assertEqual(details['duration_s'],10)

    def test_08_detect_bad_hash(self):
        r={**self.row,'wav_sha256':'0'*64}
        _,findings=check_record(self.root,r,self.aq)
        self.assertIn('WAV_HASH',[x['code'] for x in findings])

    def test_09_detect_clipping(self):
        x=self.samples.copy();x[:,0]=1.0
        path=self.root/'records/clipped.wav';wavfile.write(path,self.fs,x)
        _,findings=check_record(self.root,{**self.row,'wav_path':'records/clipped.wav','wav_sha256':sha256_file(path)},self.aq)
        self.assertIn('CLIPPING',[x['code'] for x in findings])

    def test_10_detect_incorrect_channel_count(self):
        path=self.root/'records/mono.wav';wavfile.write(path,self.fs,self.samples[:,0])
        _,findings=check_record(self.root,{**self.row,'wav_path':'records/mono.wav','wav_sha256':sha256_file(path)},self.aq)
        self.assertIn('WAV_CHANNELS',[x['code'] for x in findings])

    def test_11_detect_wrong_sample_rate(self):
        path=self.root/'records/odd_rate.wav';wavfile.write(path,32000,self.samples)
        _,findings=check_record(self.root,{**self.row,'wav_path':'records/odd_rate.wav','wav_sha256':sha256_file(path)},self.aq)
        self.assertIn('WAV_SAMPLE_RATE',[x['code'] for x in findings])

    def test_12_reject_separate_clocks(self):
        wrong={**self.aq,'sample_clock':'separate_recorders'}
        self.assertIn('UNSYNCED_CLOCKS',[x['code'] for x in validate_acquisition(wrong)])

    def test_13_reject_claimed_not_simultaneous(self):
        wrong={**self.aq,'simultaneous_sampling':False}
        self.assertIn('SIMULTANEITY_UNVERIFIED',[x['code'] for x in validate_acquisition(wrong)])

    def test_14_evidence_hash_mismatch(self):
        specimen={**self.specimens[0], 'evidence_sha256':'f'*64}
        self.assertIn('EVIDENCE_HASH',[x['code'] for x in validate_specimen(self.root,specimen,False)])

    def test_15_independent_verifier_required(self):
        sp={**self.specimens[0],'verified_by':'synthetic_a'}
        self.assertIn('VERIFIER_NOT_INDEPENDENT',[x['code'] for x in validate_specimen(self.root,sp,False)])

    def test_16_synthetic_flag_denies_training(self):
        m={"schema_version":"1.0","dataset_id":"SYNTHETIC","site_id":"SYNTHETIC_SITE",
           "is_synthetic":True,"acquisition":self.aq,"specimens":self.specimens,
           "records":[{**self.row,'specimen_id':self.specimens[0]['specimen_id']}]}
        path=self.root/'manifest.json';path.write_text(json.dumps(m))
        report=audit_manifest(path)
        self.assertFalse(report['training_eligible'])
        self.assertIn('NOT_REAL_FIELD_DATA',[x['code'] for x in report['issues']])
        self.assertEqual(report['files_evaluated'],1)

    def test_17_complete_schedule_216(self):
        rows=plan(self.specimens)
        self.assertEqual(len(rows),216)
        self.assertEqual(len({row['record_id'] for row in rows}),216)
        self.assertEqual(set(row['status'] for row in rows),{"PLANNED_NOT_RECORDED"})

    def test_18_schedule_deterministic(self):
        self.assertEqual(plan(self.specimens),plan(self.specimens))
        self.assertNotEqual(plan(self.specimens,seed=123),plan(self.specimens,seed=456))

    def test_19_heldout_specimen_no_leakage(self):
        records=[{'record_id':s['specimen_id']+'_rep_'+str(i),'specimen_id':s['specimen_id']}
                 for s in self.specimens for i in range(3)]
        out=make_splits({'site_id':'SYNTHETIC_SITE','specimens':self.specimens,'records':records})
        self.assertEqual(out['fold_count'],12)
        for fold in out['folds']:
            self.assertEqual(len(fold['test_record_ids']),3)
            self.assertFalse(set(fold['train_record_ids']) & set(fold['test_record_ids']))

    def test_20_no_single_specimen_per_class_split(self):
        specimens=[s for s in self.specimens if s['specimen_id'].endswith('-0')]
        rows=[{'record_id':s['specimen_id']+'_r','specimen_id':s['specimen_id']} for s in specimens]
        with self.assertRaises(ValueError):
            make_splits({'site_id':'SYNTHETIC_SITE','specimens':specimens,'records':rows})

    def test_21_duplicate_record_rejected(self):
        specimen=self.specimens
        rows=[{'record_id':'dup','specimen_id':s['specimen_id']} for s in specimen]
        with self.assertRaises(ValueError):
            make_splits({'site_id':'SYNTHETIC_SITE','specimens':specimen,'records':rows})

    def test_22_unknown_fault_label_rejected(self):
        sp={**self.specimens[0],'fault_label':'bearing_unknown'}
        self.assertIn('INVALID_FAULT_LABEL',[x['code'] for x in validate_specimen(self.root,sp,True)])



# Additional defensive validation tests are appended as a separate suite to
# exercise field metadata failures without using any real-machine signals.
class TestMetadataDefenses(unittest.TestCase):
    def test_empty_path(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(ValueError): safe_path(Path(d), "")

    def test_plan_zero_specimens(self):
        self.assertEqual(plan([]), [])

    def test_audit_example_is_not_ground_truth(self):
        p=Path(__file__).resolve().parents[1]/"examples"/"manifest.example.json"
        summary=audit_manifest(p)
        self.assertFalse(summary["training_eligible"])
        self.assertFalse(summary["qa_passed"])

    def test_synthetic_never_passes_independent_verification(self):
        with tempfile.TemporaryDirectory() as d:
            root=Path(d)
            evidence=root/'proof.txt';evidence.write_text('SYNTHETIC_TEST_ONLY')
            s={"specimen_id":"fake","bearing_model":"fake","bearing_serial":"fake",
               "fault_label":"healthy","inspection_by":"a","verified_by":"b",
               "verification_status":"independently_verified","verification_method":"synthetic",
               "evidence_path":"proof.txt","evidence_sha256":sha256_file(evidence)}
            result=validate_specimen(root,s,True)
            self.assertIn("SYNTHETIC_NOT_FIELD",[x['code'] for x in result])

if __name__ == "__main__":
    unittest.main()
