# Echo-Load — Phase VII-R Research Audit

**Date:** 20 December 2026  
**Scope:** acoustically identifying specific defects in physical bearings and testing false alarms, unknown-defect rejection and signal quality.  
**Classification:** exploratory research, **NOT** an industrial condition-monitoring device and **NOT** a published validated accuracy claim.

## What's inside

- `run_vii_r.py`: complete runnable benchmark. Loads 60 original MAT files by HTTP byte ranges, verifies each official SHA-256 checksum, calculates microphone-only features, trains/validates entire-bearing-disjoint models, and reproduces Phase VII-R experiments.
- `frozen_vii_q/run_ottawa.py`: **byte-identical, checksum-locked** Phase VII-Q source. No reimplementation of frozen signal extraction.
- `frozen_vii_q/test_protocol.py`: original Phase VII-Q offline protocol tests.
- `test_vii_r.py`: 10 additional offline tests (synthetic fixtures **do not** constitute experimental evidence).
- `results/observed_results.json`: numerical research observations from isolated execution, including controls and limitations.
- `results/*.csv`: direct measurements in compact table form. The runner also emits **per-record predictions**, including heldout specimen IDs, when rerun with source audio.
- `REPORT.md`: methods, measured results, interpretation, future falsification tests and failure boundaries.
- `requirements.txt`: observed Python dependency versions.
- `SHA256SUMS`: hashes of all packaged files; verify before reproduction.

**Raw third-party acoustic data is not bundled.** The original is [UORED-VAFCLS v5, University of Ottawa](https://data.mendeley.com/datasets/y2px5tg92h/5), DOI [10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5), by Mert Sehri and Patrick Dumond, licensed **CC BY 4.0**. Cite the dataset authors when using these results.

## Installation and reproduction

```bash
python -m venv .venv
# Activate .venv using the activation script for your OS
pip install -r requirements.txt
python -m unittest discover -v -p 'test_vii_r.py'
python -m unittest discover -s frozen_vii_q -v -p 'test_protocol.py'
python run_vii_r.py --output results/reproduced
```

Alternatively, point to the downloaded, **original official 3.2 GB UORED-VAFCLS version-5 ZIP**:

```bash
python run_vii_r.py --archive /path/to/UORED-VAFCLS-v5.zip --output results/reproduced
```

The default path fetches only the 60 original MATLAB entries from the version-pinned official archive using HTTP `Range` requests. It deliberately excludes the redundant XLSX, CSV and image/spectrogram archives. The source download must be reachable; no source data are generated or substituted when retrieval fails. First-time retrieval of the 60 source MAT files can transfer hundreds of MB.

**Expected verified dataset structure:** 60 MAT recordings × (420,000 rows × 5 channels), 42 kHz, 10 seconds per recording, 20 physical specimens, three recordings per specimen, microphone at column index 1 (zero-based). Stage 0 is healthy; stages 1–2 are developing and faulty for one of four families. Recorded load and RPM fields are extracted for audit but are *never model features*.

**Frozen source integrity:** `f5b874e25168c428ca3baddc0d10e7c7f9ca1f30bb48baae48719905e155547e` for `frozen_vii_q/run_ottawa.py`. The script refuses to run if this SHA-256 changes. The code, splits and noisy augmentation random seed are deterministic; floating-point differences across systems may produce small deviations.

## Experimental rules

1. Leave one **physical bearing ID** out at a time; hold all three source recordings of that bearing together. A two-second window is never counted as an independent test subject.
2. StandardScaler and SVC are trained inside each training fold. No learned parameters or model selection use the test specimen.
3. Fixed `StandardScaler + SVC(C=2, gamma='scale', class_weight='balanced')`, one held-out prediction per source recording.
4. Healthy/abnormal gate and fault subtype classifier are both trained on known training bearings only. The gate does not know the withheld test ID.
5. Unknown fault type experiments completely exclude one defect family's five physical bearing IDs from all fitting and cutoff calibration. Known-only leave-bearing-out scores determine a 95th-percentile heuristic cutoff. This **does not** imply 5% finite-sample guarantees.
6. Noise perturbations use original 2-second waveform portions with deterministic file-derived random Gaussian noise at 20 dB and 10 dB SNR. Training always uses original clean sound.
7. Quality-abstention threshold comes from the 95th percentile of the 57 **clean training recordings**' spectral-flatness proxy, independently in each bearing fold.
8. A matched-load control excludes entire bearing IDs 11–15 because ball-fault audio has load=0 whereas other classes record load=400.

## Direct observations

- Full 10-second mean-feature hybrid: **47/60 correct, 76.64% macro-F1**, from frozen VII-Q reproduced during research.
- Two-stage hybrid: **46/60 correct, 75.24% macro-F1**. Gate: **35/40 faults detected**, **3/20 healthy false alarms**.
- Strongest explored unknown-rejection method: FFT class-distance ratio, **11/40 unknown faults rejected** and **3/20 healthy recordings rejected as unknown**.
- On clean first-two-second recordings, hybrid: **48/60** correct. At 20 dB noise, **48/60**; at 10 dB, **35/60**, with **17/20 healthy false alarms**.
- Input quality gate at 10 dB noise rejected **10/60** recordings; among the 50 accepted recordings, all **17** healthy false alarms persisted.

These are measured pilot results, not proof of working fault component localization across different motors or uncontrolled industry conditions. Models were developed and compared against this dataset; independent external testing is still required.

## Production safety

This research did **not** modify the Echo-Load website, Vercel deployment or GitHub main branch. The package contains no private recordings or production credentials. It also does **not** claim to have rerun frozen ELAAF v2.1 end-to-end on Ottawa; the frozen comparison here is the **Phase VII-Q DSP/hybrid benchmark**.
