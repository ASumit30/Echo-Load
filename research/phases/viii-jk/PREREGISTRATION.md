# Echo-Load VIII-J/K preregistration

Parent 33bfac9b1b2147517cfd5cc8f3be38cd9c198113. Frozen 2 January 2027 before opening any target MAT member. Dataset DOI 10.17632/ztmf3m7h5x.6, KAIST rotating machine acoustic data. The public paper documents one no-load healthy recording and four inner/outer race defect recordings. Only file catalogue metadata and ZIP member names have been inspected. The 47,205,730-byte original acoustic ZIP matches SHA-256 5dd1371ccec00729498e2d151df13593f6400fdced8895481ff6a8a945a5962f. The files and windows are not independent machines. This is an exploratory same-rig test, not a final validation.

## Questions

1. Do previously fixed source-only scores and thresholds transfer to a new labelled bearing rig?
2. Does having a few seconds of separately collected target-normal sound change alarm rates without observing any target fault labels during fitting or calibration?
3. Do apparent 5% conformal thresholds remain meaningful under temporal dependence or domain shift?

The target-normal mode is a different commissioning assumption from the source-only mode. Report both, with training data and thresholds separated. Do not claim a fair zero-shot superiority.

## Fixed data selection and signal conversion

Extract the exact five published names: 0Nm_Normal.mat, 0Nm_BPFI_03.mat, 0Nm_BPFI_10.mat, 0Nm_BPFO_03.mat and 0Nm_BPFO_10.mat. Use published 51,200 Hz acoustic time series in Pa, not vibration or file names as features. Verify the MAT sampling interval and at least 60 seconds of finite sound. Original member hashes, MAT keys, recording lengths and unit evidence will be reported. Gain from Pa to normalized PCM is fixed at 0.1, adopted from the prior journal-rig analysis, before target audio inspection. Report clipping and the unknown relationship between target and source microphone gains. Resample each exact 2-second window to 16 kHz and insert it into the same padded 10-second int16 buffer used by the frozen Phase VIII extractor. No waveforms are committed.

One normal recording provides all target-normal data. Reserve 19 calibration windows starting at seconds 0,2,...,36. The primary held-out normal test uses five windows starting at 50,52,54,56,58 seconds. For each of the four fault recordings, select five windows starting at seconds 5,15,25,35,45. Inputs are nonoverlapping within each recording and a 12-second gap separates primary target calibration and test windows. They are nevertheless adjacent segments from the same physical run; no exchangeability or independence is assumed.

For the separate local-model experiment, the same normal run supplies fit windows at 0,2,...,10 (six windows); score-normalization windows at 14,16,...,24 (six); calibration windows at 28,30,...,46 (ten); and the same test windows at 50,52,54,56,58 (five). Gaps are two seconds between successive roles. No faulty windows enter fitting, normalization, calibration or threshold choice. Do not count five fault windows from one file as five fault specimens.

## Methods and operating conditions

Source-only baseline: use both fixed DCASE fan and pump source folds from Phase VIII Online, refit exactly the same saved audit implementation, verify source scores and thresholds against published results. Report frozen, extended rank, robust log, FFT kNN and log-Mel autoencoder; source calibration is the original 12 normal recordings. Apply the unchanged source maximum threshold corresponding to nonrandomized alpha=.10. At alpha=.05 the source-only split-conformal cutoff is infinite because calibration n=12.

Target-calibration-only condition: leave each source model and source normalization unchanged. Recalibrate each anomaly score on the 19 target-normal windows before testing, with alpha=.05 cutoff equal to the maximum, strict greater-than. This produces a finite numerical cutoff, but the windows share one recording and may not be exchangeable. No calibrated false-alarm guarantee is asserted.

Local-model condition: fit kNN (k=3), feature scaling, rank normalization and thresholds only on the target-normal fit/reference/calibration windows. Compare the unchanged frozen max-fusion, pre-existing extended-rank and robust-log transformations, and FFT kNN using alpha=.10 with ten calibration windows. Train once and score the same five normal and twenty fault test windows. No target labels influence training or thresholds. This is in-rig exploratory testing with five held-out normal windows only.

For each source and method record all individual window scores, threshold, alarms, per-fault-file summaries, AUROC and standardized pAUC at 0.1 FPR. Report false alarms out of five and hits out of twenty, plus per-original-fault-file hits out of five. AUROC is descriptive only. Comparing target windows is not independent-bearing inference, and inference at 5% FPR cannot be resolved from only five normal test windows. Preserve byte hashes, dependencies, fixed seeds, tests and caveats.

## Controlled scalar simulation

Use RNG seed 910240 and 20,000 trials per regime. In each trial form nineteen calibration scores and one test score. Set a nonrandomized 5% threshold as their maximum with strict greater-than. Test (i) IID standard-normal calibration and test, (ii) one stationary unit-variance AR(1) sequence with rho=.9 where the first nineteen values are calibration and the twentieth is test, and (iii) IID standard-normal calibration with a test normal score shifted upward by .75. Report the simulated alarm count and percentage. These are scalar synthetic score experiments, not recordings or real-machine performance. The threshold is identical in definition across regimes; no target accuracy claim follows.
