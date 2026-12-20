# Echo-Load — Phase VII-S Cross-Laboratory Acoustic Diagnosis

**Experiment date:** 20 December 2026  
**Status:** Research only — negative external-transfer result; no production deployment.

## Objective

Determine whether a microphone-only bearing fault classifier learned from a real machine-fault dataset can identify the same fault types on recordings acquired independently in another laboratory.

**Target classes:** healthy, bearing inner-race fault, bearing outer-race fault, bearing rolling-element (ball) fault. Other conditions (cage, looseness, compound faults) are **not** silently mapped to these classes.

## Verified original sources

1. **FSTF / Sidi Mohamed Ben Abdellah University**, `10.17632/n9y9c7xrz3.1` (CC BY 4.0): 75,321,462-byte downloaded archive, SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d`. Selected **24 independent source files**, four classes × three speed groups (600/1,200/1,800 RPM) × two acquisition configurations (direct mic / stethoscope), 44.1 kHz.
2. **UORED-VAFCLS / University of Ottawa**, `10.17632/y2px5tg92h.5` (CC BY 4.0): **45 original raw MATLAB recordings** from **15 physical bearing specimens**, with healthy/developing/faulty stages (15 healthy + 10 inner + 10 outer + 10 ball), 42 kHz. Every retrieved MATLAB file passed its individually published SHA-256. Microphone = MATLAB array column 2 (zero-based index 1). This is only the common-label subset of the 60-recording archive; cage-bearing specimens were excluded.

### Important source limitations

- Ottawa's ball-fault records carry load metadata `0` while the other Ottawa families carry `400`. This is an experimental confound, **not** used as a feature. A three-class load-control analysis excludes ball faults from **both** train and test.
- FSTF and Ottawa differ in microphone acquisition path, machine/test rig, fault manufacture, environment and operational conditions. Our comparison can measure **external transfer**, but cannot isolate which difference causes failure.
- FSTF provides repeated conditions on the same apparatus; it cannot independently validate unseen-machine generalization by itself.
- The previous Ottawa-only Phase VII-Q five-class score (47/60) is **not numerically comparable** with this four-class, two-laboratory evaluation.

## Preprocessing and models

- First **two seconds only** of each original recording. **One test prediction per original recording**; no window-level random splitting.
- FSTF recordings polyphase-resampled 44.1 → 16 kHz (`160/441`), Ottawa 42 → 16 kHz (`8/21`). Remove DC; normalize RMS for spectral features.
- Compare RMS, log-binned Welch FFT power (28 dimensions), band-pass (700–6,500 Hz) Hilbert-envelope log-bands (18), DCT cepstral proxy (13), and hybrid concatenated FFT+envelope (46). The DCT proxy **is not** a canonical MFCC.
- No source/test RPM or load metadata enters the learned features.
- `StandardScaler` + `SVC(C=2, gamma='scale', class_weight='balanced')`; majority-label dummy reference. Train only on one source's recordings; predict all originals in the other source, **without fitting to target labels or target data**.
- The cross-laboratory recordings have already been examined in this phase. Any candidate improvements subsequently tuned against them will be **development** evidence, not a pristine independent holdout.

## Results: source-only external transfer

| Training dataset → Test dataset | Test samples | Hybrid correctly classified | Hybrid accuracy | Hybrid macro-F1 | Healthy false alarms |
|---|---:|---:|---:|---:|---:|
| FSTF → Ottawa | 45 | 10 | **22.22%** | **9.09%** | **15/15** |
| Ottawa → FSTF | 24 | 5 | **20.83%** | **15.91%** | **4/6** |
| Ottawa → FSTF at ~1,800 RPM only | 8 | 3 | 37.50% | 27.08% | 1/2 |
| FSTF → Ottawa, no ball faults | 35 | 10 | 28.57% | 14.81% | 15/15 |
| Ottawa → FSTF, no ball faults | 18 | 4 | 22.22% | 16.93% | 5/6 |

For comparison, the four-class **FSTF → Ottawa** FFT and DCT-feature classifiers also achieved 10/45 (22.22%), and the 4-class **Ottawa → FSTF** FFT achieved 5/24 (20.83%). Some single-feature models scored slightly higher, but no general cross-domain superiority is established.

### Diagnostic collapse, not just reduced accuracy

With both FSTF acquisition configurations pooled as source, the 46-dimensional hybrid predicts **`inner` for all 45 Ottawa samples**, including all 15 healthy recordings (15 false alarms). Reversing the direction predicts `healthy` 17 times and `outer` 7 times across the 24 FSTF recordings. The classifier is acquiring laboratory-specific representations rather than invariant defect fingerprints.

The three-class load control **does not rescue** external transfer: FSTF→Ottawa hybrid predicts `inner` for all 35 samples, resulting in 10/35 correct.

## Source-only out-of-distribution (OOD) check

Nearest-neighbor distance in standardized feature space. Training reference distances are estimated excluding matching source speed groups (FSTF), or matching physical bearing IDs (Ottawa), with an approximate training-only 95th-percentile cutoff. The other dataset's labels are not used for threshold selection. **Not a conformal guarantee.**

| Source → Test | FFT rejected as OOD | Envelope rejected as OOD | Hybrid rejected as OOD |
|---|---:|---:|---:|
| FSTF → Ottawa | 45/45 | 41/45 | **45/45** |
| Ottawa → FSTF | 24/24 | 12/24 | **24/24** |

The hybrid distance check can correctly indicate **domain mismatch**, but would abstain on every target recording: **0% diagnostic coverage**. It is not a validated fault-type or unknown-fault recognizer.

## Decision

**STOP** any attempt to sell or deploy a universal part-level acoustic diagnostic model based on the existing models. External validation failed sharply despite controlled processing. Frozen original DSP / ELAAF v2.1 is not shown to outperform this result; this is a separate supervised benchmark.

Priorities for next phase:

1. Acquire multiple independent source laboratories and physical bearing specimens with matched loads and speed labels; hold out an **untouched third** dataset when possible.
2. Validate machine-independent speed / operating-load normalization, recording-device calibration and noise-robust preprocessing with training-data-only selection.
3. Build calibrated **insufficient-evidence / domain mismatch** reporting before any specific fault labels are displayed to an operator.
4. Preserve fault-specific physical evidence and known bearing geometry; do not infer root causes from spectral peaks alone.

## Reproducibility / package limitations

`run_cross_lab.py` downloads the official FSTF archive and reads only original Ottawa `.mat` members via HTTP Range, checks source hashes, and exports full predictions/metrics/OOD and an integrity manifest. Its six local offline tests passed. The **exact committed runner was subsequently fetched from GitHub and executed end-to-end against both original public dataset sources** in an isolated Firecrawl environment (Python 3.11.2); all 60 model×protocol classification results, predictions and confusion matrices reproduced the earlier measured experiment, and all six OOD metric groups matched exactly. This is a **separate verified end-to-end rerun of the committed script**, though not an independent laboratory replication or a pristine data holdout. The local container itself cannot download Mendeley sources because DNS/network access is unavailable. See `RERUN_VALIDATION.md`.

Raw third-party audio is not redistributed. No production website, `main` branch or Vercel deployment changes.