# Dataset registry and validation plan
## Acquisition in progress
Official MIMII: https://zenodo.org/records/3384388 (CC BY-SA 4.0; verify metadata and attribution before redistribution).
Six archives downloading on local Acer as of 20 December 2026: 6_dB_fan.zip, 0_dB_fan.zip, -6_dB_fan.zip, 6_dB_pump.zip, 0_dB_pump.zip, -6_dB_pump.zip. Total approximately 55.22 decimal GB. No archives committed. Completion and integrity not yet verified.
## Other candidates
MIMII DUE https://zenodo.org/records/4740355 (reported CC BY-NC-SA 4.0); MIMII DG https://zenodo.org/records/6529888; ToyADMOS2 https://github.com/nttcslab/ToyADMOS2-dataset; MaFaulDa; Ottawa motor and bearing datasets. Verify each license and metadata before use.
## Protocol
1. Verify checksums and ZIP integrity; inventory machine IDs, labels, sample rates, channels and counts.
2. Stream audio from archives locally. Group corresponding recordings across SNR conditions to avoid leakage.
3. Separate healthy training, score normalization, calibration and test partitions. Hold out machine IDs for generalization.
4. Compare log-Mel autoencoder, FFT kNN, harmonic specialist, envelope/transient specialist and max fusion. Report AUROC, pAUROC, sensitivity at fixed FPR, confidence intervals, latency and memory.
5. Test noise robustness and held-out machines. Keep target-domain calibration separate from zero-shot evaluation.
6. MIMII does not establish electrical load or RPM estimation accuracy without synchronized ground truth. Future supervised laboratory data collection requires permission and safe instrumentation.
## References
MIMII paper https://arxiv.org/abs/1909.09347
MIMII DUE https://arxiv.org/abs/2105.02702
DCASE first-shot benchmark https://dcase.community/challenge2025/task-first-shot-unsupervised-anomalous-sound-detection-for-machine-condition-monitoring
Papers and novelty claims require full-text review. No publication claims yet.