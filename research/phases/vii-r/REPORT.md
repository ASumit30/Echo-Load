# Echo-Load Research Phase VII-R — Robust Diagnosis, Unknown Faults & Noise Stress

**Executed:** 20 December 2026. **Status:** complete as exploratory research, **negative safety result**.  
**Primary source:** Mert Sehri and Patrick Dumond, *University of Ottawa Rolling-element Dataset – Vibration and Acoustic Faults under Constant Load and Speed conditions (UORED-VAFCLS)*, version 5, DOI [10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5), CC BY 4.0.

## Scientific question

Can the existing acoustic candidate architecture (1) distinguish abnormal from healthy bearings without excessive false alarms, (2) recognize specific known bearing defects on unseen physical bearings, (3) reject entirely unfamiliar fault classes, and (4) survive interference added to real recordings?

**Verdict:** Known-class identification is promising in a restricted laboratory experiment, but the tested safeguard approaches **do not meet reliability requirements**. No candidate is ready for production.

## Data integrity and evaluation

- **60/60** original MAT recording files were fetched from the official version-5 data archive with range requests and individually checked against the official file-metadata SHA-256 values.
- **20** unique physical bearings, each with one healthy and two fault-stage recordings, at **42,000 Hz** for **10 seconds** and with five measurement columns. Only zero-based column **1** (microphone) enters the classifier.
- Underlying defect classes are **inner race, outer race, rolling element (ball), cage**; healthy recordings form a fifth classification class. Each fault class corresponds to five separate physical bearings. These are still all from a single laboratory rig.
- All model fitting, feature scaling, gating and any train-only thresholds use specimens other than the heldout bearing. Source-recording-level predictions, **not correlated two-second windows**, are evaluation units.
- The loaded archive contains non-acoustic fields including RPM and load. Both were excluded from features; a fixed nominal 1,800 RPM is used to construct theoretical order features.
- **Confounding finding:** ball defect files have recorded load **0**, other families **400**. The class may be partly separable by load-induced acoustics. An entire-specimen-exclusion matched-load analysis remains necessary. Some speed variation also persists across specimens.
- Data was **previously used** to compare method candidates, so these are retrospective exploratory results and cannot represent an untouched final confirmation.

## A. Closed-set two-stage fault diagnosis

All five classes, 20 bearing-folds, features averaged over five non-overlapping two-second segments per 10-second recording. Model is fixed `StandardScaler + SVC(C=2, gamma='scale', class_weight='balanced')`. No hyperparameter search. The binary gate predicts healthy/abnormal, then a subtype classifier predicts one of the four known defect families.

| Acoustic method | Direct classifier | Direct macro-F1 | Two-stage classifier | Two-stage macro-F1 | Gate faults detected | Gate healthy FPs |
|---|---:|---:|---:|---:|---:|---:|
| FFT | 44/60 | 0.7105 | 45/60 | 0.7301 | 35/40 | 3/20 |
| FFT + envelope | 47/60 | 0.7655 | 46/60 | 0.7524 | 35/40 | 3/20 |
| FFT + envelope + order (**hybrid**) | **47/60** | **0.7664** | 46/60 | 0.7524 | 35/40 | 3/20 |
| Hybrid with RPM search bank | 47/60 | 0.7664 | 47/60 | 0.7662 | 35/40 | 2/20 |

**No two-stage improvement is established.** The hybrid two-stage method incorrectly labels five faulty recordings as healthy versus three with the direct hybrid. A specimen-cluster fixed-prediction bootstrap of two-stage minus direct hybrid accuracy gives approximate 95% percentile interval **−6.67 to +3.33 percentage points**, including zero. This bootstrap does not include all training/refitting uncertainty.

**Matched-load analysis:** exclude every recording of physical specimen IDs 11–15 (all ball-fault bearings). In the resulting 15-specimen, 45-recording, four-class data, direct hybrid yields **36/45** (0.7841 macro-F1); two-stage hybrid **34/45** (0.7408 macro-F1). This is further evidence against promoting the two-stage candidate.

## B. Entire-fault-family open-set holdout

For each experiment, all five physical bearings of the unknown fault family were excluded from **both fitting and rejection threshold calibration**. The 15 known bearings supplied 30 known defect recordings for threshold calibration using leave-known-bearing-out crossfitting. The cutoff was the **95th percentile** of the known-score distribution. A separate healthy/abnormal gate was also trained from known bearings. The output `unknown` requires both an abnormal gate and a novelty score greater than cutoff.

The thresholds are **heuristic**, not exchangeable conformal calibration, and the known-score rejection fractions are optimistically reused for setting the cutoff. Neither a nominal 5% false-rejection guarantee nor industrial reliability is established.

| Features | Unknown rule | Unknown rejected / 40 | Healthy wrongly called unknown / 20 |
|---|---|---:|---:|
| FFT | Nearest sample | 9 | 3 |
| FFT | Nearest class centroid | 7 | 3 |
| FFT | Nearest/second-nearest centroid distance ratio | **11** | 3 |
| FFT+envelope | Nearest sample | 9 | 4 |
| FFT+envelope | Nearest centroid | 8 | 4 |
| FFT+envelope | Class-distance ratio | 7 | 2 |
| Hybrid | Nearest sample | 10 | 4 |
| Hybrid | Nearest centroid | 7 | 4 |
| Hybrid | Class-distance ratio | 10 | 1 |

**Best raw unknown recall is only 27.5%**. Furthermore, among all candidate models, some healthy samples are rejected. These findings **falsify the claim** that the current proposed unknown-fault safeguards are trustworthy. The numbers above reflect a family-withheld evaluation; do not replace them with normal multiclass accuracy.

## C. Noise sensitivity with genuine audio and injected noise

This experiment uses the **first 2 seconds** of each of the 60 **real microphone recordings**. Models are trained on **clean waveforms only**. Test waveforms receive deterministic, zero-mean Gaussian additive noise with signal-to-noise ratio **20 dB** or **10 dB**. Random seed is derived from each source filename. Models, folds and labels are held constant across conditions.

**The noise is simulated, but the underlying sound source is real.** This is not a measured industrial field-noise benchmark.

| Method | Condition | Correct / 60 | Macro-F1 | Healthy false positives / 20 |
|---|---|---:|---:|---:|
| FFT | Clean | 43 | 0.6933 | 4 |
| FFT | +20 dB SNR noise | 41 | 0.6745 | 7 |
| FFT | +10 dB SNR noise | 30 | 0.5086 | 18 |
| Hybrid | Clean | **48** | **0.7863** | 2 |
| Hybrid | +20 dB SNR noise | **48** | **0.7932** | 4 |
| Hybrid | +10 dB SNR noise | **35** | **0.6092** | **17** |
| Hybrid RPM bank | Clean | 47 | 0.7637 | 2 |
| Hybrid RPM bank | +20 dB SNR noise | 47 | 0.7706 | 4 |
| Hybrid RPM bank | +10 dB SNR noise | 35 | 0.6107 | 16 |

For the hybrid, change from clean to 10 dB is **−21.67 percentage points accuracy**, approximately 95% specimen-cluster bootstrap interval **[−28.33, −15.00] percentage points**, fixed predictions, seed 20261220, 10,000 resamples. The strong deterioration is real *within this selected noise-injection protocol* but does not quantify true factory noise impact.

Note that at 10 dB SNR, the model has **zero** false negative predictions of a fault as healthy but **17/20 healthy false alarms**. Such a model could trigger unnecessary maintenance work on most healthy bearings. Fault-type accuracy also remains poor despite very high abnormal-state sensitivity.

## D. Quality-abstention candidate

A simple input quality score is the geometric mean divided by the arithmetic mean of the **28 log-frequency FFT band powers**. The rejection cutoff is the 95th percentile of that score from clean training specimens only, computed separately for every heldout-bearing fold. Score above cutoff means `abstain: recording unreliable`.

| Hybrid condition | Accepted / 60 | Correct among accepted | False alarms among accepted healthy |
|---|---:|---:|---:|
| Clean | 57 | 45/57 | 2/20 |
| 20 dB SNR | 53 | 42/53 | 4/19 |
| 10 dB SNR | **50** | **26/50** | **17/19** |

The gate rejects 10 samples at 10 dB but **fails to intercept any of the 17 healthy false alarms**. This signal-quality heuristic **is not an adequate safety boundary**. It cannot be treated as proof that a recording is diagnostic-quality merely because it passes the gate.

## Interpretation for the core Echo-Load objective

**Goal:** Identify the affected physical component and its particular fault from acoustic evidence, without unwarranted certainty.

- The current labelled experiment tests **which type of seeded defect exists within a known bearing test rig**. It does not localize a failure among multiple components of an arbitrary motor or identify causal root cause. Only one test rig and microphone are involved.
- The Ottawa baseline retains ~78% closed-set accuracy on heldout physical bearing specimens. This is a useful exploratory signal **but not enough to deploy**.
- The unknown-fault gate is ineffective, and moderate Gaussian noise leads to a damaging false-alarm rate.
- The RPM search bank **does not** improve over the ordinary hybrid on 10-second independent-bearing recordings and should not be advertised as an established advance.
- The Ball defect class has a load confound; source-recording-level group separation alone cannot eliminate confounding.
- The original frozen **ELAAF v2.1 specialist-fusion algorithm was not run end-to-end** in VII-R; comparisons here are with the unchanged Phase VII-Q *DSP/hybrid feature benchmark*, not ELAAF superiority claims.

## Next scientific experiments (Phase VII-S)

1. **Acquire multi-machine / multi-bearing datasets under matched operating speeds and loads**, independently identifying each bearing and hardware recording session. Do not continue to tune on the already-studied Ottawa recordings as though they are fresh tests.
2. Implement and test **healthy-first calibration** with a genuinely independent set of known healthy bearings; verify alarm rates before attempting full subtype classification.
3. Implement fault-family **open-set** metrics with group-disjoint calibration and multiple independent unknown defect types. Report unknown recall, known-fault rejection, and false healthy alarms together.
4. Test **real-world environmental noise and recording domain shift**, including distant microphone placement, different phone/mic models, differing loads, interference and unknown RPM.
5. Build a **component fault ground-truth protocol** that records the physical part, fault mode, fault stage, RPM and load independently and obtains confirmatory vibration/current inspection whenever possible.
6. Decide whether any genuinely new method exists *after* the independent benchmarks, not based on rebranding established processing features.

## Reproducibility, data rights and isolation

See `README.md` and `run_vii_r.py`. The runnable code pins official source version and SHA-256 per original MAT entry, verifies frozen VII-Q source bytes, and stores predictions and metrics at whole-recording resolution when executed. The bundled CSV/JSON files preserve **observed** execution metrics, not invented prospective performance figures. The generated local package includes no raw copyrighted data and changes nothing in Echo-Load production.

**Important difference between observed run and package verification:** The experiments were executed using an isolated Firecrawl research Python environment; the runner in this ZIP was constructed to independently reproduce that protocol and passed offline unit tests. It has **not** itself been executed end-to-end against source data inside the local packaging container, whose outbound DNS is unavailable. A version-pinned end-to-end rerun remains necessary before publication.
