# Phase VII-W/Online — Scientific Findings

**Date:** 21 December 2026 · **Status:** exploratory research · **Deployment approval:** NONE.

## Why this experiment matters

Echo-Load's objective is to identify the specific **physical machine component and mechanism** causing an acoustic abnormality. Earlier Phase VII-Q showed useful *within-Ottawa* unseen-bearing performance, while S/T/U repeatedly failed on **new laboratories**. The resulting decision was to explore more genuine public acoustic fault data rather than wait for the 216-recording private laboratory pilot.

We registered [the AHU source and fixed algorithms](PREREGISTRATION.md) in GitHub commit `ba6f7a1dded57eca4e18a005d3f9f371079c62a6` before opening any AHU raw waveform. Prior labels/source training were fixed, and AHU was not used for source-model hyperparameter selection.

## Source acquisition and integrity

AHU offers **30 DM and 30 PM** original 25-second (500,000×float64) MATLAB `.mat` microphone recordings, each with scalar `fs = 20000`. For each recording, verify a MATLAB 5 header, expected waveform size and finite samples. SHA-256 was calculated from **original downloaded MAT bytes**, not derived features. All 60 files succeeded. Each DM recording has a directly matching PM sample of the **same physical bearing and RPM**. There are nine fault specimen groups (`B01`-`B03`, `IR01`-`IR03`, `OR01`-`OR03`) and one healthy reference group. Individual Drive IDs, original paths, fault labels, per-file source hashes and predictions are in [results_measured.json](results_measured.json).

The source GitHub README reports nine fault bearings, each fault location (ball, inner ring, outer ring) and three defect mechanisms (pitting, crack, wear), 5 kN load and speeds 600/900/1200 RPM. **This is one physical rig**, not nine separate laboratories. The public repo had no explicit LICENSE file; raw signal bytes were not redistributed.

## Frozen feature extraction and source-only test

The [VII-S source extractor](../vii-s/run_cross_lab.py), SHA-256 `d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a`, was reused: first **2 seconds only**, resample 20,000→16,000 Hz (`resample_poly(4,5)`), demean and RMS normalize, Welch 28-band 20–7500 Hz log-power spectrum, 4th order 700–6500 Hz bandpass Hilbert envelope summarized into 18 bands from 4–600 Hz. No fault labels, RPM or microphone IDs enter the feature vector.

Models were fitted only on **24 FSTF + 45 Ottawa** original source recordings (four shared classes). Frozen preselected representations: concatenated `fft+envelope` 46D and per-record standardized 18D envelope shape, both using `StandardScaler` and `SVC(C=2,gamma='scale',class_weight='balanced')`. Exact training feature hashes:

- Hybrid: `87abbdcfffaab1d87c95827e63b5d6cd74a9869a0c7309f662a54ba58327661b`.
- Normalized envelope: `7db05bdf5efb90bc6d1b9f53f0fdc05991139c3e0f87461deb5cd5f8c05d8428`.

Both matched the VII-U frozen originals. No AHU recordings influenced model fitting.

### Third-laboratory original-file performance

Confusion matrices use rows = observed fault labels, columns = predictions, in class order `[healthy,inner,outer,ball]`.

| Method | Direct mic correct | Direct mic macro-F1 | Mirror correct | Mirror macro-F1 |
|---|---:|---:|---:|---:|
| Hybrid | **8/30** (26.7%) | 0.1333 | **9/30** (30.0%) | 0.1216 |
| Envelope shape | **4/30** (13.3%) | 0.1008 | **6/30** (20.0%) | 0.1429 |

**DM hybrid:**

```
          predicted healthy inner outer ball
healthy                0     0     2    1
inner                  3     0     6    0
outer                  1     0     8    0
ball                   3     1     5    0
```

**DM normalized envelope:**

```
          predicted healthy inner outer ball
healthy                0     3     0    0
inner                  3     1     3    2
outer                  3     3     3    0
ball                   2     1     6    0
```

**PM hybrid:**

```
          predicted healthy inner outer ball
healthy                0     0     3    0
inner                  0     0     9    0
outer                  0     0     9    0
ball                   1     1     7    0
```

**PM normalized envelope:**

```
          predicted healthy inner outer ball
healthy                0     2     1    0
inner                  3     3     3    0
outer                  2     4     3    0
ball                   1     3     5    0
```

All four source-trained runs flag **3/3** healthy recordings as faulty. Although the four classes are not equal-sized (healthy 3, other faults 9 each), the macro-F1 and confusion matrices establish serious systematic failure. Acoustic mirror equipment does not by itself fix source-domain shift.

## Exploratory within-AHU specimen holdout

For a separate **within-site** diagnostic study, exclude healthy and use 27 DM recordings of 9 fault-bearing specimens. Each fold holds out an entire `fault-location × damage-mechanism` specimen (all three RPM files); the remaining eight specimens are training data. A full 9-fold LOBO exhausts the nine physical fault specimens. No sample windows or derivative recordings overlap train and test.

| Method | Correct | Macro-F1 | Recall by location (ball / inner / outer) |
|---|---:|---:|---|
| Hybrid | **19/27 = 70.4%** | 0.6901 | 7/9 · 4/9 · 8/9 |
| Envelope shape | **22/27 = 81.5%** | 0.8123 | 8/9 · 8/9 · 6/9 |

LOBO confusion order `[ball,inner,outer]`:

```
Hybrid:                 [[7,2,0],[2,4,3],[1,0,8]]
Envelope shape:          [[8,0,1],[0,8,1],[2,1,6]]
```

**Caution:** 27 predictions come from **9 fault-bearing specimens, not 27 independent specimens**. One specimen per mechanism-location pairing; only three per location. This tests transferring the *location label* across different defective specimens in one test rig. The healthy reference is not physically independent enough to estimate a healthy false-positive rate on unseen bearings. There is no demonstration of pinpointing which bearing housing inside a complex multi-bearing assembly is defective.

## MCAD official registry audit

MCAD/GUET 2026, [DOI 10.1016/j.dib.2026.112919](https://doi.org/10.1016/j.dib.2026.112919), lists five labeled states: normal, inner-race pitting, outer-race pitting, cage fracture, and compound inner+outer pitting. Three microphones, three speeds (800/1000/1200 RPM), three load levels (0/15/30% of 6 N·m rated torque), 225 total source `.bkc` files at 32,768 samples/s and 50 min per condition. Actual official Mendeley API listing shows **53,087,704,723 total bytes** (~49.4 GiB) across the five records, each containing 45 source files. The project has not obtained/decoded the waveforms: the attempted HTTP byte range request returned an anti-automation **403** challenge, and the open-source [readbkc](https://github.com/tekniskakustik/readbkc) is a **MATLAB** reader, not a demonstrated Python solution for these particular files. Do not claim the raw audio has been acquired.

Mendeley landing pages describe CC BY 4.0 licensing. The journal article may have different re-use conditions than the datasets; follow each source's terms before redistributing. Five dataset URLs are catalogued in [DATASET_REGISTRY.md](DATASET_REGISTRY.md).

## Scientific verdict

The **new external-laboratory result is a failure**. Despite within-AHU specimen-disjoint fault-location discrimination, frozen models previously trained on independent sources cannot reliably detect the same fault classes on AHU. The field model must support unknown-domain abstention and will need additional independently labeled equipment. No result here establishes component-level diagnosis for a new, arbitrary machine. No algorithm deployed and no production branch changed.

## Reproducibility

This phase archived SHA manifests and every individual prediction on GitHub. The packaged acquisition/analysis runner passed 21 offline contract tests. Crucially, **an independent execution of the exact published runner** on newly downloaded originals also passed: 30-file AHU DM LOBO replays yielded identical per-record predictions for both methods; the full FSTF+Ottawa-trained DM+PM re-execution reproduced all four original 30-file external evaluations, identical confusion matrices and per-file predictions, and both source-training feature hashes. See `REPLAY_VERIFICATION.json`. This confirms computational reproducibility under the available upstream source conditions, **not** industrial diagnostic validity.
