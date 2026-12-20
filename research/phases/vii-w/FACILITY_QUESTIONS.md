# Structured laboratory feasibility interview (NO equipment operation)

Record date, named lab, role of respondent, and whether each answer is witnessed/document-backed. Unknown is an acceptable outcome. Do not put private staff signatures or ID copies in the public repo.

## A. Permissions and governance

1. Who has authority to approve a research visit, equipment operation, sensor mounting and use of existing recordings? Is written approval required from HoD, lab manager, equipment custodian and safety officer?
2. Who is the qualified on-site supervisor/operator? Can the undergraduate work be supervised, and are there laboratory insurance/induction requirements?
3. What rules apply to raw acoustic data, defect images, lab locations, joint authorship and publication? Would a data-use or collaboration agreement be required?

## B. Machine and specimens

4. Is there an **enclosed/guarded** motor-bench with interchangeable bearing housing and accessible emergency stop? If not, what safe alternative exists?
5. Can the machine safely operate at 900/1200/1500 RPM? What is the supplier's approved speed/load envelope and shutdown procedure? If no certified range exists, do not proceed.
6. Are at least three separately traceable healthy and three each outer/inner/rolling-element defect bearings available? Who can independently verify their fault location and dimensional severity? Do not create defects for the project.
7. Can supporting/reference bearing condition and bearing placement be documented to avoid attributing the wrong component?

## C. Instrumentation

8. Does the facility have a calibrated measurement microphone with suitable preamp/phantom power, and a physical microphone mounting jig?
9. Does it have a calibrated accelerometer and compatible constant-current conditioning if needed? Which housing location is safely accessible?
10. Does it have a properly isolated/conditioned tachometer pulse output? How many pulses per revolution, what voltage and what reference accuracy?
11. Can all THREE conditioned channels be sampled under a **verified common clock** (not merely software timestamps), at 48 kHz or a preregistered equivalent? What is the demonstrated interchannel skew?
12. Are input channels and measurement hardware galvanically safe for their proposed connection? No mains/industrial TTL/IEPE directly into an unconditioned consumer sound-card input.
13. Can the operator perform pre/post calibration, noise-floor/ambient recording, channel verification and timestamp integrity testing?

## D. Feasibility outcome

14. Which requirements are available, which need procurement, and which are prohibited? What is the earliest *possible* supervised walkthrough (not a confirmed booking)?
15. What would a smaller but honest non-fault bench instrumentation pilot look like? It can validate measurement QA but **cannot** establish defect-classification accuracy.
16. If a required element is missing, can the faculty suggest an approved external partner? Record the referral and stop the unsafe or scientifically invalid path.

## Meeting result rubric

- **GREEN — access granted for a non-operating walkthrough only**: department has provided written authorization and a supervisor; *still no permission to run.*
- **YELLOW — feasibility open**: faculty contact positive but one or more hardware/safety/data-rights needs unanswered.
- **RED — no approved access**: no sponsor, written permission or guarded instrumented rig; stop and seek referral.

The programmatic `access_gate.py` gate is stricter and will report NO-GO until all relevant signed and evidence-linked requirements are affirmed.
