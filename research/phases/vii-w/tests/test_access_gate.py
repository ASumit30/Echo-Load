import copy
import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from access_gate import CAPABILITY_KEYS, EVIDENCE_KEYS, PERMISSION_KEYS, evaluate_access

ROOT = Path(__file__).resolve().parents[1]


def sample():
    return json.loads((ROOT / "ACCESS_REGISTER.json").read_text(encoding="utf-8"))


class PhaseVIIWGateTests(unittest.TestCase):
    def test_default_no_go(self):
        r = evaluate_access(sample())
        self.assertEqual(r["status"], "NO_GO_FOR_PHYSICAL_ACQUISITION")
        self.assertFalse(r["safe_to_operate_asserted_by_software"])
        self.assertFalse(r["faculty_sponsorship_documented"])
        self.assertFalse(r["walkthrough_permission_documented"])

    def test_default_all_requirements_unverified(self):
        r = evaluate_access(sample())
        self.assertEqual(len(r["permission_blockers"]), len(PERMISSION_KEYS))
        self.assertEqual(len(r["capability_blockers"]), len(CAPABILITY_KEYS))
        self.assertEqual(len(r["evidence_blockers"]), len(EVIDENCE_KEYS))

    def test_walkthrough_is_not_machine_authorization(self):
        a = sample()
        a["permissions"]["faculty_sponsor_consented"] = True
        a["permissions"]["walkthrough_approval_written"] = True
        a["evidence_references"]["faculty_approval"] = "PRIVATE-INDEX-123"
        a["evidence_references"]["walkthrough_approval"] = "PRIVATE-INDEX-124"
        r = evaluate_access(a)
        self.assertTrue(r["walkthrough_permission_documented"])
        self.assertEqual(r["status"], "NO_GO_FOR_PHYSICAL_ACQUISITION")
        self.assertFalse(r["safe_to_operate_asserted_by_software"])

    def test_all_claims_still_require_independent_human_review(self):
        a = sample()
        for k in PERMISSION_KEYS:
            a["permissions"][k] = True
        for k in CAPABILITY_KEYS:
            a["capabilities"][k] = "verified"
        for k in EVIDENCE_KEYS:
            a["evidence_references"][k] = "PRIVATE-RECORD-REF"
        r = evaluate_access(a)
        self.assertEqual(r["blocker_count"], 0)
        self.assertEqual(r["status"], "READY_FOR_INDEPENDENT_HUMAN_SAFETY_REVIEW")
        self.assertFalse(r["safe_to_operate_asserted_by_software"])

    def test_missing_approval_blocks(self):
        a = sample()
        for k in PERMISSION_KEYS:
            a["permissions"][k] = True
        for k in CAPABILITY_KEYS:
            a["capabilities"][k] = "verified"
        for k in EVIDENCE_KEYS:
            a["evidence_references"][k] = "PRIVATE-RECORD-REF"
        a["permissions"]["machine_specific_risk_assessment_signed"] = False
        self.assertEqual(evaluate_access(a)["status"], "NO_GO_FOR_PHYSICAL_ACQUISITION")

    def test_empty_evidence_blocks(self):
        a = sample()
        for k in PERMISSION_KEYS:
            a["permissions"][k] = True
        for k in CAPABILITY_KEYS:
            a["capabilities"][k] = "verified"
        for k in EVIDENCE_KEYS:
            a["evidence_references"][k] = "PRIVATE-RECORD-REF"
        a["evidence_references"]["instrumentation_validation"] = " "
        self.assertEqual(evaluate_access(a)["status"], "NO_GO_FOR_PHYSICAL_ACQUISITION")

    def test_invalid_phase(self):
        a = sample()
        a["phase"] = "VII-X"
        with self.assertRaises(ValueError):
            evaluate_access(a)

    def test_invalid_permission_type(self):
        a = sample()
        a["permissions"]["faculty_sponsor_consented"] = "yes"
        with self.assertRaises(ValueError):
            evaluate_access(a)

    def test_invalid_capability_state(self):
        a = sample()
        a["capabilities"]["conditioned_microphone"] = "maybe"
        with self.assertRaises(ValueError):
            evaluate_access(a)

    def test_invalid_contact_status(self):
        a = sample()
        a["faculty_contacts"][0]["state"] = "approved"
        with self.assertRaises(ValueError):
            evaluate_access(a)

    def test_reject_synthetic_recording_count(self):
        a = sample()
        a["physical_recordings_acquired"] = -1
        with self.assertRaises(ValueError):
            evaluate_access(a)

    def test_reject_boolean_as_recording_count(self):
        a = sample()
        a["physical_recordings_acquired"] = True
        with self.assertRaises(ValueError):
            evaluate_access(a)

    def test_extra_contact_does_not_change_machine_gate(self):
        a = sample()
        a["faculty_contacts"].append({"name": "External lab", "state": "referred"})
        self.assertEqual(evaluate_access(a)["status"], "NO_GO_FOR_PHYSICAL_ACQUISITION")

    def test_no_automatic_operation_ever(self):
        a = sample()
        for k in PERMISSION_KEYS: a["permissions"][k] = True
        for k in CAPABILITY_KEYS: a["capabilities"][k] = "verified"
        for k in EVIDENCE_KEYS: a["evidence_references"][k] = "ref"
        self.assertIs(evaluate_access(a)["safe_to_operate_asserted_by_software"], False)

    def test_cli_json_roundtrip(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = Path(tmp) / "report.json"
            result = subprocess.run([sys.executable, str(ROOT / "access_gate.py"), str(ROOT / "ACCESS_REGISTER.json"), "--out", str(p)], stdout=subprocess.PIPE, text=True, check=True)
            self.assertEqual(json.loads(result.stdout), json.loads(p.read_text()))


if __name__ == "__main__":
    unittest.main()
