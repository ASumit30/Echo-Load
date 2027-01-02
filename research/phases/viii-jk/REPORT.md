# Echo-Load VIII-J/K: target calibration and bearing-rig evaluation

**Date:** 2 January 2027. **Status:** exploratory, research-only. No trained model or alarm is approved for deployment.

## Verdict

The frozen audited specialist-fusion alarm detected **0 of 20 selected bearing-fault windows** on the KAIST rig, for both the fan and pump source models; it made **0 of 5 selected normal-window false alarms**. With target-normal recalibration, the pump-trained FFT kNN baseline detected **20/20 fault windows with 0/5 normal-window alarms**; its source-only threshold had **20/20 hits but 5/5 false alarms**. The identical FFT outcome also appeared when trained locally on the same rig's separate normal windows. The perfect window result does **not** establish machine-level accuracy or a reliable false-alarm rate: there is only one normal recording, four fault recordings and one rig.

The isolated extended-rank and robust-log candidates avoid the frozen score's mathematical ceiling, but on this rig they did **not** establish superior anomaly detection. A candidate that can alarm is not automatically a useful detector. The frozen component here is the audited experiment-009 specialist implementation, not proof that every component of the full ELAAF v2.1 system has been re-evaluated.

## Prespecified experiment

The [protocol](PREREGISTRATION.md) was committed as `341efd79f239c7cb59088993cbfe9858903eef09` before opening a target MAT waveform. Jung et al.'s [KAIST dataset version 6](https://doi.org/10.17632/ztmf3m7h5x.6) includes sound in pascals from a rotating-machine rig. Its [Data in Brief paper](https://doi.org/10.1016/j.dib.2023.109049) describes the apparatus and fault conditions. We used the original `acoustic.zip`, publisher SHA-256 `5dd1371ccec00729498e2d151df13593f6400fdced8895481ff6a8a945a5962f`, then checked each MAT member's separate hash. All five actual selected audio members contained 3,072,000 finite values at 51,200 Hz, or 60 seconds each; the normal member's observed duration is reported directly from the file.

- Target test: five normal windows from `0Nm_Normal.mat`; five windows from each of `BPFI_03`, `BPFI_10`, `BPFO_03`, `BPFO_10`. These are 25 windows from **five recordings**, not 25 independent machines or fault specimens.
- Conversion: fixed 0.1 Pa-to-PCM gain, resampling to 16 kHz, and original two-second extractor. No selected samples clipped in 1,568,000 resampled samples across the 49 unique windows. Source and target microphone gains are not known to be equivalent.
- Source-only: earlier DCASE fan or pump model with 24 normal fit files, 12 normalization files, and 12 calibration files, unchanged threshold at alpha 0.10. The held-out source scores and thresholds were reproduced against Phase VIII for every method, and original specialist scores against the VII-K audit.
- Target-calibrated: same source model and source normalization, threshold fitted to 19 earlier target-normal windows. At alpha 0.05, the cutoff is their maximum. No fault labels were used to fit or set thresholds. The test normal segments are separated by 12 seconds from the calibration segments but come from the same normal recording.
- Local model: six target-normal fit windows, six separate normal normalization windows and ten separate normal calibration windows, with a two-second gap between successive roles; evaluate the same 25 test windows. This is an in-rig experiment, not a source-only comparison.

19 calibration windows are enough for a **finite numerical** nonrandomized cutoff at 5%. They do not guarantee 5% false alarms when windows are dependent or the future distribution changes. With only five normal test windows, the empirical rate changes in steps of 20%, and the windows are not independent. The labels identify recording conditions; differences may include recording-session or operating changes, not just the bearing defect. No new independent lab or machine has been validated.

## Results: DCASE source models transferred to KAIST

AUROC and standardized partial AUROC (pAUC) at a maximum FPR of 0.1 describe the same 25 windows for both threshold conditions. Higher is better. Source thresholds use alpha .10; target-normal thresholds use alpha .05. The comparison changes the amount of target information available, so it is **not** a zero-shot comparison.

| Source | Method | AUROC | pAUC | Source-only hits | Source-only false alarms | Target-calibrated hits | Target-calibrated false alarms |
|---|---|---:|---:|---:|---:|---:|---:|
| fan | frozen | 0.500 | 0.500 | 0/20 | 0/5 | 0/20 | 0/5 |
| fan | extended rank | 0.500 | 0.632 | 15/20 | 5/5 | 0/20 | 0/5 |
| fan | robust log | 0.500 | 0.632 | 18/20 | 5/5 | 0/20 | 0/5 |
| fan | FFT kNN | 1.000 | 1.000 | 20/20 | 5/5 | 16/20 | 0/5 |
| fan | log-Mel autoencoder | 0.750 | 0.868 | 20/20 | 5/5 | 15/20 | 1/5 |
| pump | frozen | 0.400 | 0.495 | 0/20 | 0/5 | 0/20 | 0/5 |
| pump | extended rank | 0.320 | 0.526 | 0/20 | 0/5 | 3/20 | 1/5 |
| pump | robust log | 0.460 | 0.526 | 11/20 | 2/5 | 3/20 | 1/5 |
| pump | FFT kNN | 1.000 | 1.000 | 20/20 | 5/5 | 20/20 | 0/5 |
| pump | log-Mel autoencoder | 0.500 | 0.737 | 20/20 | 5/5 | 10/20 | 0/5 |

The autoencoders reached the 50-iteration cap with convergence warnings; they are not a fully tuned upper bound. Frozen thresholds in both source folds reached `log(13) = 2.564949...`, the maximum possible score produced by their twelve-value rank reference. Strictly requiring a score to exceed that value makes triggering impossible. Recalibrating the same saturated frozen score cannot restore information lost to the ceiling. At a target-calibrated threshold, fan extended-rank and robust-log each got 0/20 faults; pump versions each got 3/20 faults with 1/5 normal alarms.

## Results: local normal-only training

The four fault-column values are hits out of five windows for BPFI 0.3, BPFI 1.0, BPFO 0.3 and BPFO 1.0, respectively. Only one recording exists per listed condition in this selection.

| Method | AUROC | pAUC | Hits | False alarms | Hits per fault recording |
|---|---:|---:|---:|---:|---|
| frozen | 0.885 | 0.868 | 15/20 | 0/5 | 5 / 5 / 5 / 0 |
| extended rank | 0.885 | 0.868 | 15/20 | 0/5 | 5 / 5 / 5 / 0 |
| robust log | 0.890 | 0.868 | 16/20 | 1/5 | 5 / 5 / 5 / 1 |
| FFT kNN | 1.000 | 1.000 | 20/20 | 0/5 | 5 / 5 / 5 / 5 |

The local FFT baseline is a reason to continue testing a simple comparator, not evidence of robust fault diagnosis. None of these results identifies which component failed; they are anomaly scores. The target rig, test windows and candidates are now examined and must not be presented as a fresh final holdout.

## Scalar simulation: calibration assumptions matter

The following is a synthetic score simulation, not audio and not a performance test on machines. Seed 910240; 20,000 trials each. Each trial compares one test score with the maximum of nineteen calibration scores, using strict greater-than.

| Score process | Alarms | Alarm rate |
|---|---:|---:|
| Independent, identically distributed normal scores | 1,046/20,000 | 5.23% |
| Stationary AR(1) normal scores, correlation 0.9 | 1,881/20,000 | 9.41% |
| Independent calibration; test mean shifted +0.75 | 3,263/20,000 | 16.32% |

These values illustrate the particular simulated dependence and shift; they are not a universal correction or an estimate of real equipment error rates. The 5.23% simulated IID rate is close to the 5% finite-sample benchmark. A larger calibration sample alone does not ensure that adjacent real windows are exchangeable.

## Reproducibility and next decisions

[Executable, fixed dependencies and instructions](README.md) · [All window-level predictions and exact scores](results.json) · [Regression checks](test-results.txt). The same input bytes and dependency versions reproduced `results.json` byte for byte. Two prior source folds, all five baseline thresholds, and archived specialist scores passed replay checks. Six additional offline regression tests passed.

1. Freeze these findings. Select an additional public acoustic dataset with multiple physical machines or bearing specimens and several independent healthy recordings per machine. Prespecify train, calibration and specimen-held-out test roles before inspecting target scores; avoid another adjacent-window-only benchmark.
2. Test FFT kNN, the frozen method and calibration alternatives under matched target-normal access. Include multiple normal sessions, sensor/operating changes, noise and a realistic held-out false-alarm evaluation. Labelled independent fault conditions are needed to quantify sensitivity.
3. Investigate which signal and acquisition factors drive the FFT result with controlled, prespecified ablations; evaluate unknown faults and component identification separately. Retain difficult counterexamples rather than tuning to this rig.
4. A public dataset or simulation can inform development, but it cannot by itself validate a specific deployment environment. Real deployment remains subject to independent recordings and prospective field evaluation.
