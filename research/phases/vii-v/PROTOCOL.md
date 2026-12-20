# Echo-Load — Phase VII-V controlled measurement protocol

**Version:** preregistered pilot design v0.1. **Status:** no physical recordings acquired, no classifier trained, research only. **Prepared:** 21 December 2026.

## Scientific objective

Measure how much acoustic energy is causally attributable to a **known defective physical component**, rather than an equipment identity, load setting, RPM, recording device, or background sound. Fault *location* is not inferred from a single microphone; the present endpoint is the independently verified bearing fault **type**, with the defective bearing position documented. A single microphone cannot localize two nearby bearings without further controlled evidence, sensor arrays, or documented geometry.

The Phase VII-U external-domain results (7/32 from either prior candidate) do not support a generalizable classifier. This phase collects evidence; it does **not** optimize a classifier against already exposed external holdouts.

## Physical specimens — minimum feasibility design

| Fault label | Separate physical bearings | Physical evidence required |
|---|---:|---|
| healthy | 3 | unique ID/serial; inspection shows no known defect, with examiner's statement and photographs |
| inner_race | 3 | professionally verified inner race defect; documented defect location, extent, provenance |
| outer_race | 3 | professionally verified outer race defect; documented defect location, extent, provenance |
| rolling_element | 3 | professionally verified rolling element defect; location, count, provenance |
| **Total** | **12** | individual specimen-level independent verification |

This is **12 physical specimens**, not 12 windows from one machine. Class IDs are fixed before recordings begin. A bearing reused across speeds, loads or days remains a **single group** in all model splits. A supplier label without an inspected physical defect is *provisional*, not accepted ground truth. The person who verifies a specimen should be independent of the person who performed the initial inspection. Preserve raw dated evidence outside GitHub.

For scientifically credible cross-equipment claims, collect multiple independently assembled rigs at separate sites and reserve an **entire untouched laboratory** as the final holdout. Three specimens/class supports only a small feasibility pilot with wide uncertainty; it is **not** a basis for industrial fault accuracy claims.

## Fixed controlled pilot acquisition

- **Rig:** supervisor-approved enclosed bearing/motor test stand, with guarding, emergency stop, vibration/temperature monitoring, rated load capacity and signed risk assessment. Never induce a fault in an unguarded live machine or tamper with motor wiring. Use already manufactured/verified defect specimens supplied by an authorized laboratory.
- **Acquisition:** concurrently sample one measurement microphone, one properly conditioned accelerometer near the documented bearing housing, and one electrically isolated/conditioned tachometer pulse signal. All three must share a *validated* acquisition sample clock (not merely the same computer wall-clock). The pilot input file is one three-channel WAV per run at **48,000 samples/s**. A device with multiplexed channels cannot be assumed simultaneous without measured skew correction.
- **Analog signal safety:** microphone may require phantom supply; accelerometer may require IEPE constant-current excitation; TTL/industrial tachometer outputs can exceed sound-interface inputs. Use an approved measurement front end and channel-appropriate isolation/attenuation. Do not connect unknown voltages or line/mains signals to a sound card.
- **Orientation:** fix microphone mount at **200 mm** and **90 degrees** to a documented reference face, measured against the same surface for all specimens. Log actual positions and any deviation; the orientation is a *pilot convention*, not a standard or universal optimum. Also record sensor serial, mount point, conditioning, reference clock, sensor gains, and amplifier clipping limits.
- **Operating speeds:** 900, 1,200, and 1,500 RPM (subject to rig manufacturer's and specimen supplier's safe rated range). Every 10-second measurement must include valid conditioned tach pulses; reject unsteady speeds (>5% pulse-period CV) and speed mismatch (>5% planned).
- **Operating load settings:** nominal 0 N and 20 N **only when both loads are explicitly authorized by the rig engineer and mechanically safe**. These are placeholders for a controlled two-level pilot, not universal safe bearing loads. If not approved, revise the protocol and preregister changes **before collection**; do not run an unapproved load.
- **Repeats:** three independent 10-second acquisitions per speed×load combination on each specimen, under verified stable conditions. **12 × 3 × 2 × 3 = 216** original recordings, roughly 1.24 GB for uncompressed float32 three-channel WAV before metadata/backups. Include idle/background recordings and calibration sweeps as separate controls; do not treat them as healthy bearings.
- **Ordering:** pseudorandomize specimen order and speed/load/repeat combinations using the logged seed `20261221`. A trained laboratory operator may reorder for safety; record the actual order and justification. Try to balance environmental and thermal drift across classes. Do not mistake repeated measurements of one specimen for 18 independent specimens.
- **Reference ground truth:** store physical inspection evidence, fault family, defect dimension if measurable, original specimen identity, operating condition, known healthy/defective background bearing position, and before/after photos where possible.
- **Independent instruments:** microphone-acoustic detection is the *candidate input*; accelerometer/tachometer/inspection data provide auxiliary validation evidence. The primary microphone-only model may not consume vibration/tach as hidden predictors unless a separately preregistered multimodal baseline is run.

## Session procedure

1. Supervisor checks guard, electrical condition, load/rating, calibration documentation and shutdown/stop criteria. Record session ID, device firmware, environmental conditions and operator IDs.
2. Photograph and verify specimen ID and mounting location; verify the reference bearing condition. Check microphone distance and sensor mounting using a drawing or fixed jig.
3. Record ambient/idle baseline, acoustic calibration check and accelerometer self-test separately; do not mix test/calibration signals.
4. Verify shared-clock acquisition and per-channel ADC range with a controlled benign test; make sure tach pulses are correctly conditioned and counted.
5. Run the randomized, approved operating setting, monitor temperature/vibration and stop immediately for unsafe behaviour. Once steady, record at least 10 seconds with all three channels concurrently.
6. Compute SHA-256 from original WAV, freeze the bytes and metadata; run quality checks without deleting failed attempts. Any rerun must use a new ID with a declared reason.
7. At end of session, repeat calibration check; note temperature, microphone changes, sensor relocations, and power-supply changes. A shift in microphone mounting forces a new documented acquisition domain.
8. Have an independent verifier sign specimen evidence and sensor/condition records before marking a file eligible for scientific evaluation.

## Quality acceptance and rejection

| Gate | Automatic check | What must remain a human check |
|---|---|---|
| Specimen | unique ID, class, evidence path and hash, different inspectors | photograph and actual defect location physically match the specimen |
| Channel mapping | WAV has 3 channels and 48kHz; metadata matches | sensor wiring, analog conditioning, actual simultaneous clock and skew |
| Integrity | each recording's SHA-256 matches manifest; finite samples | supply chain provenance, sensor gain drift, integrity of initial recording |
| Signal | no channel >=99.5% digital full scale; no near-silent channels | saturation earlier in the sensor/conditioning chain; noise floor and interference |
| Speed | tach edges, pulse-to-pulse CV <=5%, RPM within 5% of target | tach alignment and pulses/revolution set correctly; no missing/multiple pulses |
| Coverage | >=3 specimens per class, metadata for all experimental conditions | balanced independent acquisition, physically safe implementation of load conditions |
| Train/test | all recordings of a bearing remain together | external-lab separation, rig/domain confounds, human label review |

**Important limitation:** Passing software QA is **not** verification that a fault exists. `training_eligible: true` is a necessary automated metadata/format check, not a sufficient scientific-quality certification. Do not train on data until the lab verifies the physical evidence and actual sensor configuration.

## Evaluation and preregistration

- Split primary research evaluations **by entire physical specimen**, never by waveform window. Record all individual predictions and confusion matrices. With one rig, these are *within-rig specimen transfer* only.
- No selected model may be deployed from this pilot. The truly independent external-site holdout stays unopened while developing and selecting models. If external laboratory data are unavailable, explicitly report **not evaluated**, not estimated accuracy.
- Publish dataset documentation and cryptographic manifests, not raw audio or identifying staff photos, until data consent, lab policy and redistribution license are resolved.
- Reuse existing frozen VII-U raw evaluation scores as **negative motivation only**. Do not promote VII-T's post-hoc best result as true generalization.

## Primary technical references

- ISO 13373-1:2002, vibration measurement and collection procedures: https://www.iso.org/standard/21831.html
- ISO 13373-2:2016, vibration signal processing and presentation: https://www.iso.org/standard/68128.html
- ISO 13373-3:2015, rotating machinery vibration diagnostics guidance: https://www.iso.org/standard/40840.html
- ISO 20816-3:2026, broad-band industrial machine vibration evaluation; **not a bearing-fault diagnosis standard**: https://www.iso.org/standard/89922.html
- NI simultaneous vs multiplexed sampling: https://www.ni.com/docs/en-US/bundle/ni-daqmx/page/multisimulsamp.html
- NI shared timing architecture: https://www.ni.com/en/support/documentation/supplemental/06/timing-and-synchronization-features-of-ni-daqmx.html
- IEC 61672-1 (sound level meter performance requirements, not compulsory for this proposed uncalibrated fault dataset): https://webstore.iec.ch/en/publication/5708
- IEC 60942:2017, acoustic calibrator specification: https://webstore.iec.ch/en/publication/62131
