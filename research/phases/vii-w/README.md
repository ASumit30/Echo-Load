# Echo-Load — Phase VII-W: Laboratory Access and Feasibility

**Research-only status:** laboratory candidates identified; no one contacted, no lab access confirmed, no recording collected. Prepared 21 December 2026.

**Purpose:** Convert Phase VII-V's controlled physical measurement specification into an actionable, supervisor-approved access request at VSSUT Burla. This is **not** an authorization to use equipment and does **not** imply that any listed equipment exists or is available for this project.

## What is already done

- Verified official department and specialty-contact pages; recorded reasons to contact each party in `FACILITY_SHORTLIST.md`.
- Prepared two appropriate faculty outreach emails in `OUTREACH_DRAFTS.md`. **Neither has been sent.**
- Compiled `PROJECT_BRIEF.md`, `FACILITY_QUESTIONS.md`, `EQUIPMENT_MATRIX.csv`, and `ACCESS_REGISTER.json`.
- Added a read-only, standard-library-only access gate (`access_gate.py`). This checks required fields and evidence links; it cannot independently verify a signature, equipment guards, or safe machine operation.
- Phase VII-V's original design, code and tests remain the engineering baseline. See [`../vii-v/PROTOCOL.md`](../vii-v/PROTOCOL.md) and [`../vii-v/LAB_HANDOFF.md`](../vii-v/LAB_HANDOFF.md).

## Priority order

1. Ask **own EEE department HoD** for a faculty sponsor and a short introduction to the relevant Mechanical Engineering machine-design / vibration specialist.
2. Ask **Mechanical Engineering HoD** whether an *existing guarded* rotating-machine test bench with an interchangeable bearing housing is available for supervised measurements. The department lists a Dynamic and Vibration Laboratory; availability of a fault-bearing rig is **unverified**.
3. Ask the EEE measurement/instrumentation faculty whether synchronous 3-channel logging is possible using **properly conditioned and isolated** microphone, accelerometer and tachometer inputs.
4. If a single VSSUT facility cannot meet the requirements, obtain **written cross-department or external-lab referral** rather than modifying any operating machine or creating defects.
5. Only after written lab approval and a machine-specific safety assessment: conduct a **non-fault, stationary electronic/sensor dry-run** and supervisor-led bench walkthrough. Physical rotating-machine recordings require separate permission and appropriately qualified staff.

## Expected outcomes and what is not done

Phase VII-W exits successfully only with a **named consenting faculty supervisor**, written lab-access approval, documented rig feasibility, a justified acquisition instrument chain, safe test plan, realistic specimen availability and clear data rights. A negative or unavailable answer is an important research result that should trigger external referral, not a fabricated clearance.

No inquiries or approvals have been sent or received from the institutions listed here. Do not infer equipment ownership or acceptance from their web pages.

## Commands

```bash
python access_gate.py ACCESS_REGISTER.json --out GATE_RESULT.json
python -m unittest discover -s tests -v
```

Default status is **NO-GO for acquisition**, intentionally. `ACCESS_REGISTER.json` is a proposed tracking schema with publicly listed contact data and unconfirmed statuses. Never store private staff signatures, IDs or raw recordings in the public repository.

## References

1. VSSUT EEE department: https://www.vssut.ac.in/department/electrical-electronics-engineering/
2. VSSUT Mechanical Engineering department: https://www.vssut.ac.in/department/mechanical-engineering/
3. VSSUT Mechanical Laboratory (legacy/development site; inventory subject to confirmation): https://dev.vssut.ac.in/department/laboratory/mechanical-engineering/
4. VSSUT EE department: https://www.vssut.ac.in/department/electrical-engineering/
5. Dr. Bibhuti Prasad Sahoo measurement/instrumentation profile: https://www.vssut.ac.in/department/faculty-profile/electrical-electronics-engineering/bibhuti-prasad-sahoo
6. VSSUT published older faculty inventory for condition monitoring: https://www.vssut.ac.in/department/faculty/mechanical-engineering/
