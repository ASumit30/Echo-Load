# Echo-Load — Phase VII-P: Real-acoustic fault-type pilot

**Date:** 20 December 2026  
**Status:** Real recordings acquired and benchmarked; speed-held-out *exploratory* results, **not** independent-machine proof.

## Executive summary

Successfully downloaded two public acoustic bearing archives in an isolated Firecrawl research browser. The small Figshare dataset (one 60-second MP3 per condition) was audited but not used for reported classification accuracy because its split would necessarily mix windows from the same recording.

Primary benchmark: **FSTF Mechanical Laboratory acoustic bearing dataset** by Abdelbaset Ait Ben Ahmed, version 1 (27 Dec 2023), https://doi.org/10.17632/n9y9c7xrz3.1, **CC BY 4.0**. Downloaded original ZIP (75,321,462 bytes), SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d`. Its 36 usable `.mat` files were decoded: six health/fault classes (healthy, inner-race, outer-race, rolling-element, looseness, combined inner+outer+ball), three operating speed categories (600, 1200, 1800 RPM), and two recording configurations (stethoscope and direct microphone). Original files contain a `float64 x` column and have different durations; the direct-microphone outer-race files last only 2.00 s, whereas others last 10–20 s.

All files were truncated to their **first 2.00 seconds** to avoid learning class-specific clip duration. **One feature vector and one test prediction per original recording**; short windows of the same file were NOT split between train and test. The original file is the statistical unit.

### Main result

| Method | Direct microphone: correct / 18 | Direct microphone macro-F1 | Stethoscope: correct / 18 | Stethoscope macro-F1 |
|---|---:|---:|---:|---:|
| RMS only + SVM | 6 | 0.3016 | 5 | 0.2454 |
| FFT logbands + SVM | 7 | 0.3651 | 10 | 0.5460 |
| Envelope logbands + SVM | 7 | 0.3611 | 7 | 0.3472 |
| Order + SVM | 11 | 0.5675 | 7 | 0.3859 |
| DSP+envelope+order hybrid + SVM | 12 | 0.6540 | 11 | 0.6026 |
| **Hybrid + RPM uncertainty bank** | **14** | **0.7651** | **11** | **0.5881** |
| Hybrid + acoustic 1x RPM refinement | 13 | 0.6968 | 10 | 0.5123 |

Accuracy of the bank on the *direct-mic* speed-transfer task: **14/18 = 77.78%**, versus **12/18 = 66.67%** for the fixed-speed hybrid. The bank improved two of 18 paired cases and worsened zero; this is not sufficient to claim superiority. Under pooled-sensor leave-speed-out evaluation, the bank scored **25/36 = 69.44%**, versus **24/36 = 66.67%** for the fixed hybrid. The bank did not improve stethoscope-specific accuracy.

**Major negative results:** Only **one of three** healthy direct-mic recordings was recognized by the bank (two false alarms out of three healthy samples). When trained using all stethoscope recordings and tested on all direct-mic recordings, bank performance fell to **3/18 = 16.67%**, macro-F1 0.1439. The reverse microphone transfer was **7/18 = 38.89%**, macro-F1 0.2843. These are strong warnings against general-purpose deployment.

## Methods and design decisions

- **Split:** For each speed in [600,1200,1800], train on other two speed groups, test on the held-out speed. Fits are separate per sensor configuration and pooled; no source `.mat` file appears in both partitions. 18 test records across three folds for each sensor, or 36 for pooled. 
- **Prevented metadata confounding:** A preliminary run used actual nominal RPMs embedded in filenames (e.g. certain faults had 636/642/648 RPM). These values could correlate with labels. The corrected main experiment instead uses **600, 1200 or 1800 RPM for every class at the matching speed setting**. The preliminary results are not the scientific headline.
- **Representations:** Standardized FFT log-band energies, Hilbert envelope spectral bands, nominal-RPM order-matched envelope intensities, and concatenated hybrid representations. One new representation pools the top two order-response values across nine shaft-speed factors spanning approximately ±8%. A second candidate refines RPM toward the strongest 1× raw-spectrum line within the same speed interval.
- **Classifier:** `StandardScaler` + `SVC(C=2, gamma='scale', class_weight='balanced')`, fixed without post-hoc optimization. Six classes; metric is unweighted macro-F1 and original-recording accuracy.
- **Sensor-transfer stress test:** Train on one microphone configuration across the three available speeds and predict the other configuration. This has no independent training-machine validation either.
- **Computing environment:** Python 3.11.2, NumPy 2.4.6, SciPy 1.17.1, scikit-learn 1.9.1 (isolated Firecrawl research runtime). The code in `benchmark_fstf.py` reproduces the protocol locally using the original pinned archive.

## Important limitations

1. **Not a held-out-bearing or held-out-machine test:** The dataset's fixed physical fault conditions are observed at multiple speeds. The same bearing defect is present across folds, even though the **source recordings** differ. Its accuracy cannot estimate performance on independently manufactured bearings or unfamiliar machines.
2. The 36 recordings yield only 18 held-out predictions per microphone modality. Per-class metrics are based on three physical recordings each; there is no meaningful high-confidence comparative significance.
3. The six-way **combined** label is one class, not a decomposition of simultaneous causes. There is no unknown-fault detection, measured physical localization, calibrated confidence, fault severity or root-cause validation.
4. **Frozen ELAAF v2.1 was not rerun end-to-end.** The candidate representations in this pilot are research adaptations of the VII-O idea with a supervised SVM; exact ELAAF harmonic specialists require independently verified bearing geometry and matched training. Do not compare scores as if the full ELAAF architecture had been benchmarked.
5. Speed values are **metadata-derived nominal operating speeds**, not automatically measured RPM. Thus no real tacholess RPM accuracy has been demonstrated.
6. A model could exploit differences peculiar to the physical bearings, microphone positions, RPM controller, background noise, or other fixed fault-class-specific recording conditions. Equal-duration analysis mitigates only duration confounding.
7. The research results have now been inspected on the FSTF dataset. **FSTF is a development benchmark from this point onward**, not an untouched final validation set. Model comparisons are exploratory.
8. The downloader fetches a third-party academic dataset; its availability, redirects and file hashes may change. Reject unverified versions until manually inspected.

## Exact source files and licensing

- FSTF: https://data.mendeley.com/datasets/n9y9c7xrz3/1 ; dataset DOI: https://doi.org/10.17632/n9y9c7xrz3.1 ; CC BY 4.0; ZIP SHA-256 as above.
- One-file-per-class exploratory Figshare audit: https://figshare.com/articles/dataset/bearing_fault_sound_singal_zip/21130786 ; DOI https://doi.org/10.6084/m9.figshare.21130786 ; CC0 ; MD5 `155e0e227ced23174104b651087921ce`; four real mono 44.1kHz MP3 recordings with 60.38–60.95 s durations, not used for validation.
- Research baseline: local frozen `Echo-Load-Phase-VII-O.zip` from the previous phase. Its original synthetic results were **not** treated as real-machine evidence.

## Reproduce on a networked development machine

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_benchmark_fstf.py
python benchmark_fstf.py --download --output out
```

Alternatively download the FSTF version-1 ZIP directly from its official Mendeley page and run `python benchmark_fstf.py --archive PATH_TO_ZIP --output out`. Do not unzip in advance; the script reads MATLAB archives in memory. It verifies the ZIP SHA-256 and outputs `results.json`, `predictions.csv`, and `recordings.csv`. The raw third-party dataset is not bundled with this report.

The `results_measured.json` file preserves the primary run summary. The official publication should use the user-rerun complete `out/` outputs and an independently held-out bearing-level dataset before accuracy claims.

## Next action — Phase VII-Q

Before optimizing classifiers, acquire the University of Ottawa UORED bearing dataset, verify physical bearing identifiers, and implement **leave-one-bearing-out** or other truly physically independent partitions. Evaluate true machine-level sensitivity, false positives among healthy bearings, RPM robustness and microphone-domain shift. A good score on FSTF alone is insufficient for a paper claiming general machine fault diagnosis.

**No production website, GitHub branch, main branch or Vercel deployment was changed during this experiment.**
