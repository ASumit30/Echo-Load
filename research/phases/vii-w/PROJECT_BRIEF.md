# Echo-Load — One-page laboratory collaboration brief

**Applicant:** A Sumit Ranjan, first-year B.Tech (Electrical & Electronics Engineering), VSSUT Burla. **Project:** Echo-Load — acoustic detection and component-specific fault identification in electrical machines. **Status:** independent student research; no official university sponsorship claimed.

## Problem and motivation

Acoustic machine-fault classifiers that look promising on one recording setup may fail badly in another. Our experiments evaluated real bearing microphone recordings from FSTF, Ottawa, and a preregistered MAFAULDA test. In the third-laboratory evaluation, frozen models each correctly identified **7 of 32** recordings. We therefore need physically inspected specimens and accurate reference measurements before extending a classifier.

## Proposed supervised pilot (subject to facilities, permissions, and safety)

- **Scientific target:** distinguish healthy, inner-race, outer-race and rolling-element defects at a documented bearing location; avoid claiming that one microphone physically localizes multiple similar bearings.
- **Ground truth:** initially plan 12 separate physically inspected bearings, three per class, each with unique specimen ID and independent inspection record.
- **Recorded evidence:** microphone audio + housing accelerometer + tachometer, acquired from a common verified sample clock, with machine guarding and appropriate analog signal conditioning. Only the microphone is intended as the candidate diagnosis input; acceleration/RPM provide reference validation.
- **Pilot schedule (not yet authorized):** three approved speed settings × two **machine-approved** loads × three repeated 10-second acquisitions/specimen. Proposed 216 recordings. The load values in the existing VII-V protocol are placeholders and MUST be approved or revised BEFORE testing.
- **Quality controls:** fixed microphone geometry, pre/post calibration, logged ambient background, original WAV hashes, clipping/RPM QA, specimen-disjoint evaluation. The previous Phase VII-V software has 26 passing offline tests; it has not run on a physical rig.

## Immediate request

Please advise whether a faculty-supervised initial meeting and feasibility walkthrough are possible. We seek a research mentor, the correct Mechanical Engineering and EEE/EE lab contacts, and a non-operating review of available rig/specimens/DAQ. We are **not requesting permission to energize machinery in this first meeting** and will not create bearing defects or bypass existing guarding.

## Required approvals before physical testing

- Named faculty principal supervisor, a trained machine operator and lab manager approval.
- Written machine-specific risk assessment and approved guard/E-stop/operating limits.
- Verified analog conditioning and common-clock/synchronization demonstration.
- Consent/ownership/publication rules for sensor data, specimen inspections and equipment use.
- Safety and feasibility review of actual proposed speeds, loads, bearings and instrumentation.

**Evidence and code:** https://github.com/ASumit30/Echo-Load/tree/research/phase-vii/research/phases/vii-v
