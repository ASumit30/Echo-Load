# Echo-Load Phase VII-V — laboratory handoff checklist

**Current state:** No physical dataset captured. Obtain lab authorization and physical hardware before running any motor. This checklist does not replace machine-specific operating procedures.

## Required before first session

- [ ] Institution/lab and trained supervisor approve the experiment, guarding, emergency stop, permitted speed and **actual mechanical load values**.
- [ ] Enclosed safe rig with documented good reference bearing and verified damaged bearings; **three different physical specimens per class**, 12 minimum, externally marked with immutable IDs.
- [ ] Photos/microscopic inspection documenting the exact fault, defect extent, specimen ID and location. Two distinct people sign inspection and independent verification.
- [ ] Proper microphone and calibrated signal chain; certified accelerometer power/conditioning; isolated/tachometric pulse interface. No direct unconditioned TTL/mains/IEPE into consumer mic ports.
- [ ] Three channels acquired on a **verified common physical clock**; channel order mic, accelerometer, tachometer; logged ADC and conditioning calibration.
- [ ] Fixed mic stand (proposed 200 mm at 90 degrees to a named reference plane), accelerometer mounting position and fixed tach pulse-per-revolution value.
- [ ] 48,000 samples/s, at least 10 seconds of continuous data per original recording; no file crop prior to SHA-256 archive.
- [ ] Approved actual 900/1200/1500 RPM and load schedule; **do not run 20 N unless explicitly rated and approved**.
- [ ] Background/idle, calibration before/after and emergency stop logs, kept distinct from bearing healthy samples.
- [ ] Secure, non-public data storage and permissions for defect photographs and raw acoustics; at least two verified backups.

## File handoff per session

1. Original **three-channel WAV** in a private `records/` folder.
2. `wav_sha256`, specimen ID, session ID, capture UTC, operator pseudonym, RPM target, measured load, microphone distance/angle, repeat number.
3. Inspection evidence and hash plus independent verifier IDs (never publish personal photos publicly).
4. Measurement hardware manufacturer/model/serial, actual channel calibration and shared-clock validation document.
5. Quality-control report from `python -m echo_vii_v.qa path/to/manifest.json --out qa_report.json`.
6. Any failed/aborted run retained with reason rather than silently discarded.

## Approval boundary

**Run** is authorized only after supervisor confirms hardware safety. **Training** is authorized only after evidence, QC and data governance review. **Publication** is authorized only after independent validation on physically unseen specimens and a separate untouched acquisition site. Code tests alone do not authorize any of these actions.
