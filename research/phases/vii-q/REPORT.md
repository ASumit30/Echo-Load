# Echo-Load Research Phase VII-Q — Unseen-bearing acoustic fault classification

**Study date:** 20 December 2026  
**Status:** Executed exploratory **real-recording leave-one-physical-bearing-out (LOBO)** evaluation. Not an industrial or independent-machine validation. No deployment changes.

## Executive verdict

On the University of Ottawa UORED-VAFCLS dataset (version 5), a DSP + envelope + nominal-order hybrid achieved **47/60 recording-level correct classifications (78.33% accuracy, macro-F1 0.7664)** across **20 leave-one-bearing-out folds**. This is an important step beyond the preceding FSTF leave-speed-out test because the same bearing specimen never appears in training and testing. It is not proof of generalization to a new motor or test facility, and it does not show a statistically significant improvement over other representations.

**The RPM-search-bank variant performed identically to the fixed-speed hybrid** on the main 10-second experiment: 47/60, macro-F1 0.7664, with the same confusion matrix. No claim of improvement is supported.

**The operating-condition confound is serious:** recorded ball-fault files carry `load=0`, whereas normal and the other fault files carry `load=400`. Acoustic differences may reflect load rather than the fault type. Therefore, the original five-class experiment is a broad dataset diagnostic experiment, not a clean causal test of fault fingerprints.

Excluding all five ball-fault specimens, including their healthy recordings, leaves 15 physical bearings / 45 recordings (healthy, inner, outer, cage; all with recorded load=400). The four-class hybrid achieves **36/45 correct (80.0%, macro-F1 0.7841)**. Differences in recorded shaft-speed distributions remain possible confounders.

## Primary sources and license

- **Dataset:** Mert Sehri and Patrick Dumond, *University of Ottawa Rolling-element Dataset – Vibration and Acoustic Faults under Constant Load and Speed conditions (UORED-VAFCLS)*, Mendeley Data, **version 5**, DOI **[10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5)**, CC BY 4.0. Official landing page: https://data.mendeley.com/datasets/y2px5tg92h/5. Methodological article: https://pmc.ncbi.nlm.nih.gov/articles/PMC10331275/ (documents the load discrepancy for ball-fault specimens).
- Dataset metadata (60 individual raw MATLAB source files with per-file SHA-256): https://data.mendeley.com/public-api/datasets/y2px5tg92h .
- ZIP endpoint: https://data.mendeley.com/public-api/zip/y2px5tg92h/download/5 . This contains ~3.24 billion bytes, **mostly non-required formats and processed spectrogram assets**. The reproduced runner uses `remotezip` HTTP range requests to fetch **only** the 60 MATLAB entries, verifying each against the official source hash. No third-party audio is redistributed.
- Previous exploratory method: Phase VII-P, local `Echo-Load-Phase-VII-P.zip`. It evaluated six conditions on the 36-record FSTF dataset under held-out speeds, *not* held-out physical bearings.

## Raw dataset audit (executed)

- **60/60** individual `.mat` files downloaded through byte-range reads of the official ZIP and verified against the Mendeley `content_details.sha256_hash` for each original file.
- **20** distinct physical bearing IDs, each with **3** measurements: `H_{id}_0.mat` healthy, `{fault}_{id}_1.mat` developing fault, `{fault}_{id}_2.mat` faulted.
- Fault families: `I` = inner race (IDs 1–5); `O` = outer race (IDs 6–10); `B` = rolling element/ball (IDs 11–15); `C` = cage (IDs 16–20). Healthy files from all 20 IDs.
- Each file contains **420,000 rows × 5 channels**, corresponding to 10 s × 42 kHz. **Column 2, zero-based index 1, is microphone audio**. Other channels, including RPM/load metadata, were excluded from feature extraction and model fitting.
- Recorded nominal RPM values are not equal across all families; the files for outer race include higher values. Ball-fault recordings have a distinct load setting (`0` vs `400`). These factors can be encoded acoustically despite excluding metadata fields.
- The files were not split into short segments across training/testing. One final classification and metric contribution corresponds to each **original source recording**.

## Predeclared experimental protocol

- **CV:** Leave one **physical bearing ID** out (20 folds); train on all recordings from other bearings and test on all recordings from held-out bearing. Standardization fitted separately inside each training fold. No source recording, specimen, or derived window crosses the split.
- **Input:** Only audio, microphone column 2. Each 10 s file is divided into five nonoverlapping 2 s windows. Feature vectors from the five windows are averaged for the main analysis. First-2-second-only ablation is also reported.
- **Classes:** healthy (20 recordings); inner race (10); outer race (10); ball (10); cage (10). Developing and fully faulty stages are included in the same *fault family*, not a severity classifier.
- **Baseline:** majority class; RMS-only; FFT log-power bands; envelope log-power bands; DCT of FFT bands (cepstral proxy, **not** MFCC); FFT + envelope; FFT + envelope + nominal-speed rotational orders; and FFT + envelope + ±8% RPM-bank order features.
- **Fixed classifier:** training-only `StandardScaler` followed by `SVC(C=2, gamma='scale', class_weight='balanced')`. No selection or optimization on held-out labels. Nominal-order features use a **common fixed 1800 RPM** assumption, not the recorded RPM column and not a learned tacholess estimator.
- **Metrics:** five/four-way macro-F1, recording accuracy, confusion matrix and healthy false-alarm counts. No calibration, fault probability or root-cause accuracy estimated.
- **Code environment:** Hosted isolated Python 3.11 with NumPy 2.4.6, SciPy 1.17.1 and scikit-learn 1.9.1. The bundled script provides reproducible data retrieval, version/hash checks and all predictions.

## Measured results — main five-class LOBO benchmark

| Model | Correct / 60 | Accuracy | Macro-F1 | Healthy false alarms / 20 |
|---|---:|---:|---:|---:|
| Majority-class | 20 | 33.33% | 0.1000 | 0 |
| RMS-only | 30 | 50.00% | 0.4410 | 9 |
| FFT log-band SVM | 44 | 73.33% | 0.7105 | 4 |
| Envelope-band SVM | 41 | 68.33% | 0.6554 | 5 |
| Cepstral proxy | 44 | 73.33% | 0.6856 | 1 |
| FFT + envelope only | **47** | **78.33%** | 0.7655 | 2 |
| FFT + envelope + order hybrid | **47** | **78.33%** | **0.7664** | 3 |
| Hybrid + RPM uncertainty bank | **47** | **78.33%** | **0.7664** | 3 |

Confusion matrix for hybrid (rows ground truth, columns predicted; class order **healthy, inner, outer, ball, cage**):

```text
                pred:H  pred:I  pred:O  pred:B  pred:C
true healthy      17       0       1       2       0
true inner         0       9       0       1       0
true outer         1       0       5       2       2
true ball          1       0       0       9       0
true cage          1       1       0       1       7
```

### What the main result does **not** show

- The hybrid correctly distinguishes **5/10 outer-race recordings**. The overall 78.33% is not evidence of strong performance for every fault.
- The hybrid flags **37/40** anomalous recordings as nonhealthy (92.5% sensitivity at its default multiclass argmax decision), while incorrectly flags **3/20** healthy recordings (15% false-positive rate). Those are dataset-specific counts, **not** a calibrated detector operating point.
- Healthy-false-alarm rate is lower with the DSP+envelope model (2/20), which performs equally in total accuracy. A combined model is not automatically a better safety choice.
- Averaging over 10 s did not universally improve results over a first-2-second ablation; the main hybrid's 2-second score was **48/60 (80%)**. Do not use duration comparisons to optimize on this already-inspected dataset.

### Uncertainty

A specimen-group bootstrap of fixed LOBO predictions (5,000 resamples, one whole held-out bearing at a time) gave an approximate **95% percentile interval 66.67%–88.33%** for hybrid accuracy. This does not account for all training-set variation or dataset selection and is **not** a clinical/industrial confidence guarantee.

## Matched-load control — remove all ball specimens

There are **10 ball-fault recordings** from five physical specimens. Removing those five entire specimen IDs also removes their **five healthy** recordings. The matched-load subset therefore contains **45 recordings from 15 specimens** across healthy, inner, outer and cage categories, all metadata load=400.

| Model | Correct / 45 | Accuracy | Macro-F1 | Healthy false alarms / 15 |
|---|---:|---:|---:|---:|
| Majority-class | 15 | 33.33% | 0.1250 | 0 |
| FFT | 33 | 73.33% | 0.7190 | 2 |
| Envelope | 30 | 66.67% | 0.6522 | 3 |
| FFT + envelope only | 35 | 77.78% | 0.7575 | 1 |
| Hybrid | **36** | **80.00%** | **0.7841** | 1 |
| Hybrid + RPM bank | **36** | **80.00%** | **0.7841** | 1 |

Controlled-subset hybrid confusion (rows/columns **healthy, inner, outer, cage**):

```text
                pred:H  pred:I  pred:O  pred:C
true healthy      14       0       1       0
true inner         0       9       1       0
true outer         0       0       6       4
true cage          2       1       0       7
```

Fixed-prediction specimen bootstrap approximate 95% interval: **66.67%–93.33%**, based on only 15 independent specimen groups. **Speed and acquisition differences remain uncontrolled.**


## Exploratory unknown-fault-family rejection (executed)

A separate open-set stress test **withheld one complete fault family at a time**, including all five physical bearing IDs from that family, from training and calibration. Remaining 15 specimens were used to construct standardized nearest-neighbor acoustic reference distances. Calibration scores came from **leave-one-known-bearing-out** cross-fitting within that known-only training set (45 records). The heuristic rejection threshold was the **95th percentile of those known calibration distances**. The 10 fault recordings from the unseen family and their 5 corresponding healthy recordings were then scored. Neither threshold nor model was fitted on unknown fault recordings.

This is a *heuristic distance test*, **not conformal calibration** and **not a valid finite-sample 5% false-rejection guarantee**. Known calibration folds use 14 bearing specimens while final reference fitting uses 15, and distances are not directly exchangeable.

| Previously unseen fault | FFT rejected | FFT+envelope rejected | Hybrid rejected |
|---|---:|---:|---:|
| Inner race | 0/10 | 0/10 | 0/10 |
| Outer race | 6/10 | 6/10 | 6/10 |
| Ball | 0/10 | 0/10 | 0/10 |
| Cage | 1/10 | 0/10 | 0/10 |
| **All unknown faults** | **7/40** | **6/40** | **6/40** |

For the **hybrid**, **4/20 healthy recordings from withheld-bearing specimens were also incorrectly rejected as unknown**. The hybrid's unknown rejection sensitivity is **15%**, with a 20% healthy rejection rate on those specimens.

**Conclusion:** The proposed open-set distance heuristic **fails**. No claim of reliable unknown-fault recognition is supported. This failure must be addressed before presenting Echo-Load as a safe general-purpose diagnosis system. It also cannot decompose **compound faults**; Ottawa provides isolated fault labels, while the previous FSTF combined-fault class is not a suitable independent-specimen compound test.


## Phase VII-Q research decision

**Keep** DSP+envelope as the simple benchmark and the nominal-order hybrid as a candidate. **Do not promote the RPM uncertainty bank**, as it yielded no gain over the fixed-speed hybrid on the independent-bearing dataset. Do not describe the model as ELAAF v2.1: full frozen ELAAF specialist fusion was **not** executed end-to-end on Ottawa data.

**Do not interpret class prediction as validated component localization or causal root-cause diagnosis.** The labels describe which artificial bearing defect was installed on an experimental rig; they do not establish that the system can locate arbitrary faulty components inside unknown motors, nor that it can distinguish alternative real-world causes with calibrated confidence.

**Unknown faults and compound faults remain open.** Ottawa has four isolated fault categories; the preceding FSTF dataset has a combined label but not independently varied physical specimens sufficient for compound decomposition. An evaluation of unknown-class rejection must withhold entire defect families and calibrate thresholds only on training data without using the unknown class as tuning data.

## Next phase — VII-R

1. Independently verify bearing specimen + operating condition metadata and seek a second motor/rig with multiple independent specimens under matched loads and speeds.
2. Build **healthy/abnormal two-stage** classification and calibrate a reject/abstain state using training-only, specimen-grouped calibration.
3. Conduct an **unknown fault-family holdout** (never fit unknown class or thresholds on heldout unknown samples); report unknown recall and known-class rejection at a specified false-alarm rate.
4. Repeat on a different microphone/range/location and multiple machines where data permit. No production integration until these gates pass.

**Environment/production:** The experiments ran in an isolated research browser. There were **no changes** to the Echo-Load production website, GitHub main branch or Vercel deployment. The raw original recording ZIP is **not redistributed**. All figures above come from executed experiments, not simulated scores.
