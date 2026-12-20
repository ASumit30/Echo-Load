# Phase VII-V data contract

The dataset root contains one manifest JSON, a private `records/` folder, and a separate restricted-access `evidence/` folder. A full specimen inventory and actual acquisition records are required. Do not push the private data folders to public GitHub.

## `manifest.json`

- `schema_version`: literal `"1.0"`.
- `dataset_id`: descriptive unique pilot identifier. `site_id`: acquisition laboratory / test rig domain identifier.
- `is_synthetic`: explicit **false** only for physically acquired, reviewed recordings. All examples and generated tests must set `true`.
- `acquisition`: one unchanging channel clock and instrument configuration for the declared recordings. If configuration changes, start a new session/manifest.
- `specimens`: array of independently labelled **physical** bearings. Fault labels: `healthy`, `inner_race`, `outer_race`, `rolling_element`. Do not automatically label `unknown` or `compound` as an existing family.
- `records`: array of independent raw measurement files; repeated captures are still linked to the same physical `specimen_id`.

## `acquisition` required fields

| Field | Example | Purpose |
|---|---|---|
| `device_model`, `device_serial` | lab DAQ model, unique inventory code | identify capture device |
| `sample_clock` | `hardware_shared` | common physical acquisition clock declaration |
| `simultaneous_sampling` | `true` | validated simultaneity declaration, independently checked at setup |
| `channel_order` | `["microphone","accelerometer","tachometer"]` | indexed WAV layout |
| `sample_rate_hz` | `48000` | exact sample rate for pilot |
| `pulses_per_rev` | `1` | **verified** tachometer pulses per shaft revolution |
| `signal_conditioner` | qualified conditioning chain ID | no unknown electrical levels at inputs |
| `mic_model`, `accel_model`, `tach_model` | model IDs | physical sensor provenance |
| `calibration_reference` | calibration record ID | reference to dated calibration documentation |

Store calibration certificates, IEPE sensitivity, volts-to-Pa/acceleration conversion and cross-channel skew **outside** the public GitHub repository. The automatic auditor cannot establish whether metadata is physically true.

## Per-specimen `specimens[]`

| Field | Meaning |
|---|---|
| `specimen_id` | persistent physical bearing ID; one group across all repeat measurements |
| `bearing_model`, `bearing_serial` | physical source identity |
| `fault_label` | independent reference classification, not model prediction |
| `verification_status` | `independently_verified` only after actual evidence review; otherwise `pending` |
| `verification_method` | inspection method, examiner report and method version |
| `inspection_by`, `verified_by` | different pseudonymous human IDs |
| `evidence_path`, `evidence_sha256` | private evidence file and its content hash |

Do not treat a hash or signed status field alone as proof of a physical fault: inspection and specimen tracking must be independently reviewed.

## Per-recording `records[]`

| Field | Example | Meaning |
|---|---|---|
| `record_id` | `S-001_900rpm_0N_rep1` | globally unique raw recording key |
| `specimen_id` | `S-001` | specimen grouping key |
| `session_id` | `lab-session-01` | physical session identifier |
| `operator_id` | `operator-A` | pseudonymous acquisition operator |
| `capture_utc` | ISO-8601 timestamp | actual acquisition UTC time |
| `rpm_target` | 900, 1200, 1500 | target condition; measured RPM comes from tach pulses |
| `load_n` | 0 or 20 | *approved* load setting; actual loading calibration separately documented |
| `repeat_index` | 1, 2, 3 | independent acquisition, never a waveform slice |
| `mic_distance_mm`, `mic_angle_deg` | 200, 90 | measured sensor geometry relative to documented reference plane |
| `wav_path`, `wav_sha256` | `records/real.wav`, SHA-256 hex | raw signal identity and integrity |

`qa.py` returns a failure if the waveform is missing, the hash differs, the tachometer is invalid, data is synthetic, or specimen verification is incomplete. The pilot's `training_eligible` flag means **automated validity only**; laboratory/safety review remains mandatory.
