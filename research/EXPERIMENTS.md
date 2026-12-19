# Experimental history
Reported synthetic results only; different experiments use different generators and cannot be compared as a common leaderboard.
| ID | Method | Reported outcome |
|---|---|---|
| 001 | FFT vs order normalization | Unseen-speed AUROC .548 vs .698; both 100% false alarms |
| 002 | Interference suppression, acoustic RPM, calibration | Best AUROC .7652; RPM MAPE .223%; calibrated FPR 6.6%, sensitivity 22.47% |
| 003 | Harmonic residual and ratios | AUROC .9246, FPR 5.56%, sensitivity 76.48%; amplitude fault sensitivity 35.28% |
| 004 | Independent harmonic score fusion | kNN best AUROC .8147; sensitivity 53.52%; fusion failed to improve baseline |
| 005 | Temporal EWMA/CUSUM | CUSUM gradual/abrupt sensitivity 92.8%/95.8% under independent noise; 31.8%/49.3% under strong correlation |
| 006 | AR residual CUSUM | Failed to outperform raw CUSUM; persistent mean shifts attenuated |
| 007 | Multiscale GLR | Failed to outperform raw CUSUM; strong correlation remains limiting |
| 008 | Multiview features | AUROC .8503 vs harmonic .8314; impulse sensitivity 70.56% for envelope/transient specialist |
| 009 | Specialist max fusion | AUROC .8464, FPR 1.39%, sensitivity 57.41%; concatenation AUROC .7839 |
Reported totals: 21,450 synthetic audio recordings and 117,900 synthetic feature trajectories. Zero real industrial recordings benchmarked. These totals and metrics require reproduction from original scripts and logs.
## Decisions
Retain CUSUM as temporal baseline; do not promote AR residual or GLR replacements. Max fusion is a candidate, not a validated production model. Freeze synthetic optimization pending real data.
## Targets (aspirational)
AUROC >= .95, pAUROC >= .80, sensitivity >=90% at FPR <=5%, RPM error <=2% steady state, processing latency <=500 ms excluding acquisition. Report uncertainty and per-machine results.