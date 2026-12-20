#!/usr/bin/env python3
"""Read-only research feasibility gate; NEVER a machine operation authorization.

The output is an administrative checklist, not a hardware safety certification.
Evidence refs are pointers to *private* signed paperwork, not actual signatures.
Do not enter raw personal data or private document contents into a public repo.
"""
from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Any

PERMISSION_KEYS = (
    "faculty_sponsor_consented",
    "walkthrough_approval_written",
    "operation_approval_written",
    "machine_specific_risk_assessment_signed",
    "trained_machine_operator_assigned",
    "lab_manager_signed_off",
    "data_rights_written",
)
CAPABILITY_KEYS = (
    "guarded_interchangeable_bearing_rig",
    "emergency_stop_and_ratings_verified",
    "verified_independent_specimens",
    "conditioned_microphone",
    "conditioned_accelerometer",
    "isolated_conditioned_tachometer",
    "common_clock_three_channel_48khz_daq",
    "pre_post_sensor_calibration",
    "speed_and_load_within_signed_machine_limits",
    "guarding_earthing_ppe_approved",
    "secure_data_storage",
)
EVIDENCE_KEYS = (
    "faculty_approval", "walkthrough_approval", "operation_authorization",
    "risk_assessment", "operator_and_lab_manager", "instrumentation_validation",
    "specimen_inspection", "data_governance",
)
VALID_CONTACT_STATES = {"not_contacted", "draft_prepared", "request_sent", "replied", "declined", "referred", "meeting_held"}


def evaluate_access(register: dict[str, Any]) -> dict[str, Any]:
    """Conservatively report blockers; never issue a go-to-operate command."""
    if not isinstance(register, dict):
        raise TypeError("Access register must be a JSON object")
    if register.get("phase") != "VII-W":
        raise ValueError("Unexpected research phase")
    permissions = register.get("permissions", {})
    capabilities = register.get("capabilities", {})
    evidence = register.get("evidence_references", {})
    if not all(isinstance(x, dict) for x in (permissions, capabilities, evidence)):
        raise ValueError("Permission, capability and evidence groups must be objects")
    for key in PERMISSION_KEYS:
        if key in permissions and type(permissions[key]) is not bool:
            raise ValueError(f"Permission {key} must be boolean")
    for key in CAPABILITY_KEYS:
        if key in capabilities and capabilities[key] not in {"verified", "unverified", "unavailable"}:
            raise ValueError(f"Capability {key} has invalid status")
    for contact in register.get("faculty_contacts", []):
        if not isinstance(contact, dict) or contact.get("state") not in VALID_CONTACT_STATES:
            raise ValueError("Invalid contact tracking status")
    num_recordings = register.get("physical_recordings_acquired", 0)
    if type(num_recordings) is not int or num_recordings < 0:
        raise ValueError("physical_recordings_acquired must be a non-negative integer")

    permission_blockers = [key for key in PERMISSION_KEYS if permissions.get(key) is not True]
    capability_blockers = [key for key in CAPABILITY_KEYS if capabilities.get(key) != "verified"]
    evidence_blockers = [key for key in EVIDENCE_KEYS if not isinstance(evidence.get(key), str) or not evidence[key].strip()]
    sponsor = permissions.get("faculty_sponsor_consented") is True and bool(str(evidence.get("faculty_approval", "")).strip())
    walkthrough = sponsor and permissions.get("walkthrough_approval_written") is True and bool(str(evidence.get("walkthrough_approval", "")).strip())
    all_fields_documented = not (permission_blockers or capability_blockers or evidence_blockers)

    # Even when every field is marked verified, this software cannot certify hardware,
    # validate a signatory or authorize machine operation. ALWAYS require an independent human review.
    return {
        "phase": "VII-W",
        "status": "READY_FOR_INDEPENDENT_HUMAN_SAFETY_REVIEW" if all_fields_documented else "NO_GO_FOR_PHYSICAL_ACQUISITION",
        "safe_to_operate_asserted_by_software": False,
        "faculty_sponsorship_documented": sponsor,
        "walkthrough_permission_documented": walkthrough,
        "permission_blockers": permission_blockers,
        "capability_blockers": capability_blockers,
        "evidence_blockers": evidence_blockers,
        "blocker_count": len(permission_blockers) + len(capability_blockers) + len(evidence_blockers),
        "physical_recordings_acquired": num_recordings,
        "warning": "An administrative checklist is not proof of an actual signed approval, functioning guard, safe rig, or tested synchronization. A qualified supervisor must inspect and independently authorize all activity.",
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Echo-Load Phase VII-W administrative feasibility audit, not safety certification")
    parser.add_argument("register", type=Path)
    parser.add_argument("--out", type=Path, default=None)
    args = parser.parse_args()
    result = evaluate_access(json.loads(args.register.read_text(encoding="utf-8")))
    payload = json.dumps(result, indent=2, sort_keys=True) + "\n"
    if args.out is not None:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(payload, encoding="utf-8")
    print(payload, end="")


if __name__ == "__main__":
    main()
