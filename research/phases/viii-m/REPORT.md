# Phase VIII-M: four-device MFAD transfer and local-normal baseline

**Date:** 2 January 2027. **Verdict:** neither the frozen detector nor the local FFT baseline is ready for reliable use across these devices and recording sessions. This is a research evaluation, not a deployed system.

## What changed

We tested a newly selected dataset for Echo-Load, [MFAD v1](https://doi.org/10.5281/zenodo.25626424), published by Tomono, Tsujimura and Tanaka. The [authors' paper](https://arxiv.org/abs/2612.49166) describes four model-factory devices in one soundproof laboratory and warns that recording-day drift can resemble anomalous behavior. The devices are one conveyor (C1), one evaporator (P1) and two spray units (S1/S2). Abnormal states are deliberate setting or component changes, not necessarily naturally occurring faults. This study cannot prove arbitrary bearing diagnosis or factory performance.

The [protocol](PREREGISTRATION.md) and exact [120-file selection](selection.csv) were committed as `1d13d861304546ce67d9e2ed3ec2d486021e0cc6` before opening these target waveforms. We selectively downloaded all 120 original WAVs; **every file matched the publisher's SHA-256**. No raw files are redistributed. Across the 3,840,000 resampled target samples used by this experiment, no output samples clipped.

For each device, ten 180-second normal takes came from one continuous recording condition: three fit, three reference and four calibration takes. The same condition supplies all three roles, so they are not independent sessions. Test data are ten separately recorded normal takes and ten separately recorded abnormal takes per device; no test recording condition appears in its training/calibration data. The result is 80 test clips from four physical devices in one room, not 80 independent machines. Each full file was reduced to its center two seconds with the same frozen extractor used in Phase VIII.

The recording dates expose a major limitation:

| Device | Normal fit/reference/calibration | Normal test | Anomaly test |
|---|---|---|---|
| C1 | 14 Jan | 14 Jan | both conditions 15 Jan |
| P1 | 15 Jan | 15 Jan | both conditions 19 Jan |
| S1 | 14 Jan | 2 Mar | one condition 15 Jan; one 25 Feb |
| S2 | 14 Jan | 20 Feb | one condition 15 Jan; one 20 Feb |

All dates are in 2026. C1/P1 test normals come from a different recording mode on the same date as training. S1/S2 test normals were recorded weeks later. Dates and operating settings are confounded with labels in parts of this selection; the results cannot isolate fault detection from drift or other session differences.

## Machine-local models trained on normal sound

Each table cell is **AUROC; abnormal clips alarmed / normal clips alarmed**. There are ten abnormal and ten normal clips per device. Higher AUROC is better; a healthy alarm is undesirable. The macro AUROC is the simple mean of the four device-specific AUROCs, not a population estimate or a pooled machine accuracy.

| Method | Macro AUROC | C1 | P1 | S1 | S2 |
|---|---:|---|---|---|---|
| Frozen specialist fusion | 0.526 | 0.61; 0/0 | 0.59; 0/0 | 0.50; 0/0 | 0.40; 5/7 |
| Extended-rank fusion | 0.474 | 0.69; 2/0 | 0.61; 3/2 | 0.20; 0/0 | 0.40; 5/7 |
| Robust-log fusion | 0.505 | 0.83; 3/2 | 0.54; 4/2 | 0.20; 0/0 | 0.45; 3/1 |
| FFT kNN | 0.605 | 1.00; 10/3 | 1.00; 10/7 | 0.42; 10/10 | 0.00; 5/10 |

For the local FFT baseline, anomaly hits by condition were: C1 **5/5 + 5/5**, P1 **5/5 + 5/5**, S1 **5/5 + 5/5**, and S2 **0/5 + 5/5**. However, S1 and S2 each alarmed on **all ten normal test clips**. The C1 and P1 AUROC values are 1.00 on these small, dependent samples, yet their selected thresholds still caused 3/10 and 7/10 normal alarms. Good ranking and a usable alarm threshold are different requirements.

These local models use the same ten available normal takes per machine but not the same internal fitting arrangement: specialist fusion fits on three, normalizes on three and calibrates on four; FFT kNN fits on six and calibrates on four. All fit only normal recordings. Four calibration takes support a finite maximum threshold at nominal alpha .20; they do **not** support a finite nonrandomized 5% threshold, and common-session dependence and drift mean even the 20% nominal level is not guaranteed. No test labels selected any threshold.

## Previously fitted DCASE source models

The fan and pump source folds were replayed against archived specialist scores and Phase VIII predictions before target evaluation. Both log-Mel autoencoders reached their 50-iteration training cap with convergence warnings. Source-only and target-calibrated variants share the same source-trained scores and therefore the same AUROC, but the latter uses four target-machine normal calibration takes and is not a zero-shot method.

In the next table each cell is **abnormal clips alarmed / normal clips alarmed** under the target-calibrated threshold. Each denominator is ten. Source-only results follow separately.

| Source | Method | Macro AUROC | C1 | P1 | S1 | S2 |
|---|---|---:|---:|---:|---:|---:|
| fan | frozen | 0.500 | 0/0 | 0/0 | 0/0 | 0/0 |
| fan | extended rank | 0.502 | 2/0 | 3/2 | 0/1 | 0/0 |
| fan | robust log | 0.515 | 2/0 | 3/4 | 0/1 | 0/0 |
| fan | FFT kNN | 0.490 | 10/0 | 5/1 | 0/3 | 2/10 |
| fan | log-Mel autoencoder | 0.375 | 5/0 | 5/5 | 0/2 | 4/8 |
| pump | frozen | 0.525 | 3/1 | 0/0 | 0/0 | 0/0 |
| pump | extended rank | 0.560 | 3/1 | 1/0 | 0/1 | 0/0 |
| pump | robust log | 0.590 | 3/2 | 1/0 | 0/1 | 0/0 |
| pump | FFT kNN | 0.422 | 10/0 | 5/1 | 0/6 | 1/10 |
| pump | log-Mel autoencoder | 0.440 | 10/2 | 9/6 | 0/4 | 2/10 |

The source-only thresholds are unchanged from the prior DCASE source calibration, with nominal alpha .10. Cells again show abnormal alarms / normal alarms, each out of ten:

| Source | Method | C1 | P1 | S1 | S2 |
|---|---|---:|---:|---:|---:|
| fan | frozen | 0/0 | 0/0 | 0/0 | 0/0 |
| fan | extended rank | 7/9 | 10/10 | 10/10 | 10/10 |
| fan | robust log | 8/9 | 10/10 | 10/10 | 10/10 |
| fan | FFT kNN | 10/10 | 10/10 | 10/10 | 10/10 |
| fan | log-Mel autoencoder | 10/10 | 10/10 | 10/10 | 10/10 |
| pump | frozen | 0/0 | 0/0 | 0/0 | 0/0 |
| pump | extended rank | 0/0 | 0/0 | 10/10 | 9/9 |
| pump | robust log | 2/0 | 10/10 | 10/10 | 10/10 |
| pump | FFT kNN | 10/10 | 10/10 | 10/10 | 10/10 |
| pump | log-Mel autoencoder | 10/10 | 10/10 | 10/10 | 10/10 |

In this table, `10/10` means **all ten anomalies alarmed and all ten normal clips also alarmed**. The local and target-calibrated results use nominal alpha .20 because they have only four calibration takes; the source-only alpha is .10 with twelve source files. Their target-data assumptions and nominal thresholds differ, so a direct zero-shot superiority claim is unsupported. The source specialist is the archived experiment-009 component, not a full end-to-end replay of every ELAAF v2.1 component.

## Scalar calibration simulation

As a post-hoc mathematical illustration, 50,000 synthetic trials used four calibration scores, one test score and the maximum calibration value as a strict threshold. For independent standard-normal scores, **9,983/50,000 (19.97%)** test scores exceeded the cutoff, near the 20% expected under exchangeability. With stationary AR(1) scores at correlation .9 the rate was **26.13%**; with independent calibration scores and a test-normal mean shifted by +0.75 it was **41.09%**. These are simulations of scalar scores, **not MFAD audio or measured false-alarm rates in a factory**.

## Reproduction and next decision

[Executable and instructions](README.md) · [All source and local predictions](results.json) · [Per-condition results](condition_summary.csv) · [Locked file identities](selection.csv) · [Regression log](test-results.txt). All eight regression tests passed, including tests for calibration leakage and corruption rejection. A second complete execution against the same verified bytes reproduced `results.json` byte for byte. The simulation uses seed 910242 and is reproducible from [simulation.py](simulation.py).

The highest priority is a protocol with **multiple separate normal sessions for fit, calibration and test**, plus anomalies and normals recorded under closely matched conditions. Test on additional independent machines or laboratories and include operating-day controls. Record one outcome per independent recording condition or machine, not just per derived window. No model from this phase should be promoted to the website or described as reliable industrial fault detection.
