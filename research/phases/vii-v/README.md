# Echo-Load — Phase VII-V Field Measurement Pilot

**Status:** LAB-READY RESEARCH TOOLING; **ZERO physical field recordings collected**. Safe hardware, physical specimen inspection and independent laboratory participation must be provided before collection. No machine fault model is trained or deployed by this package.

## Why this phase exists

Phases VII-S to VII-U found that models recognizing bearing faults on one dataset often fail badly on another. Phase VII-U's prospectively sampled third-laboratory MAFAULDA test was **7/32 for both frozen and normalized-envelope models**, with no outer-race faults correctly recognized. A new dataset with verified physical component ground truth and source-independent evaluation is more important than additional fitting to those development datasets.

This phase delivers a laboratory measurement protocol, independent verification schema, recording-quality auditor, prospective randomized capture planner, safe optional three-channel recorder and physical-specimen-heldout split generator.

## Deliverables

| File | What it provides |
|---|---|
| [PROTOCOL.md](PROTOCOL.md) | Specimen inventory, fixed speeds/load levels/repetitions, measurement procedure, QA gates, methodological limitations, original source links |
| [SAFETY.md](SAFETY.md) | Safety/conditioning requirements, consent and no-fabricated-data rules |
| [echo_vii_v/qa.py](echo_vii_v/qa.py) | SHA-256 checks, channel count/sampling, tach pulses/RPM, clipping, metadata, specimen evidence, condition and coverage auditing |
| [echo_vii_v/plan.py](echo_vii_v/plan.py) | Randomized 216-run schedule generated from actual inspected specimen inventory |
| [echo_vii_v/splits.py](echo_vii_v/splits.py) | Leave-one-physical-specimen-out folds without recording/window leakage |
| [echo_vii_v/capture.py](echo_vii_v/capture.py) | Optional live capture on lab-approved **conditioned three-channel** interface; requires optional `sounddevice` |
| [examples/manifest.example.json](examples/manifest.example.json) | Explicitly synthetic, incomplete metadata template that is **not eligible** as genuine research evidence |
| [tests/test_phase_vii_v.py](tests/test_phase_vii_v.py) | Purely synthetic quality-control and leakage prevention regression tests |

## Installation and commands

From the `research/phases/vii-v/` directory:

```bash
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v

# Creates rows marked PLANNED_NOT_RECORDED, NOT real observations:
python -m echo_vii_v.plan path/to/real_manifest.json --out planned_runs.csv

# Checks actual verified WAV files, evidence files and metadata. Exit 2 if rejected:
python -m echo_vii_v.qa path/to/real_manifest.json --out qa_report.json

# Generates grouped evaluation splits. Does not train or evaluate a model:
python -m echo_vii_v.splits path/to/real_manifest.json --out specimen_splits.json

# Optional ONLY AFTER supervised, approved signal-conditioning and shared-clock validation:
python -m pip install sounddevice
python -m sounddevice  # list input devices
python -m echo_vii_v.capture --device 2 --out field_data/record_001.wav --confirm-conditioned-hardware
```

**Important:** The live capture records three channels of a compatible measurement interface; it does not acquire external vibration/tach devices automatically. A phone/laptop's built-in microphone alone cannot meet this phase's synchronized sensor requirement. A false `--confirm-conditioned-hardware` flag never makes unsafe input wiring acceptable.

## Planned pilot coverage — not collected

12 independent bearings × 3 speeds × 2 authorized load conditions × 3 repeats = **216 original 10-second acquisitions**. Three specimens/class is intentionally a small feasibility minimum, not industrial statistical validation. The number may need to be increased after feasibility and lab availability review.

## Acceptance / reporting

- Raw original files and personnel evidence stay off GitHub. Store SHA-256 in a controlled audit manifest and copy it to reproducibility metadata without personal information.
- Full results are withheld until the laboratory has acquired verified physical data. There are **no actual VII-V accuracy, F1, false-alarm, or cross-machine scores yet**.
- `training_eligible` in the auditor means only *automated checks passed*. Independent human review is still required to confirm real faults, calibration and common-clock timing.
- Models trained in a single laboratory still **cannot** establish between-laboratory transfer. Maintain one untouched external-site holdout for the final analysis.
- Do not modify the public website, GitHub `main`, Vercel deployment or frozen VII-U experiments from this research code.

## Preceding evidence and standards

[Phase VII-U](../vii-u/REPORT.md) | [ISO 13373-1](https://www.iso.org/standard/21831.html) | [ISO 13373-3](https://www.iso.org/standard/40840.html) | [NI shared clocks](https://www.ni.com/en/support/documentation/supplemental/06/timing-and-synchronization-features-of-ni-daqmx.html)
