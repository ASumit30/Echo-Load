# Echo-Load research status — 20 December 2026

## Replicated and measured

- **VII-K ELAAF pilot:** historical nine synthetic experiments rerun. Empirical calibration ceiling `ln(13)` produces 0 alarms on the 64 anomaly + 64 healthy per duration 2s/10s tests. Attempts at unsaturating thresholds did not convincingly outperform the reference autoencoder. See archived original scripts and report.
- **VII-N/VII-O:** controlled synthetic fault classification, simulator-internal ground truth. RPM search and refinement improved some simulated conditions but calibration and interference failure modes remained.
- **VII-P FSTF:** 36 real source recordings (six fault classes, three speeds, two capture configurations). Direct microphone held-out-speed RPM bank 14/18 correct; stethoscope-to-direct transfers can collapse to 3/18. This is **not a new-bearing holdout**.
- **VII-Q Ottawa:** 60 real microphone source recordings, 20 physical bearings, all bearing IDs disjoint across training/test. Hybrid 47/60 correct, macro-F1 0.7664 (five classes). RPM bank identical. Matched-load subset excludes ball-fault specimens due to load metadata confound; hybrid 36/45.
- **VII-Q unknown-family rejection:** simple proposed rejection test recognizes 6/40 withheld fault recordings and rejects 4/20 withheld healthy recordings.
- **VII-R:** two-stage hybrid 46/60 vs direct 47/60; strongest considered unknown-rejection rule only 11/40; at 10 dB added Gaussian-noise SNR, original 2 s hybrid drops 48/60 to 35/60, with 17/20 healthy false alarms. Spectral-flatness quality gate does not solve it.

## Critical interpretation

These research rounds reuse the same Ottawa corpus and classifier design; performance is exploratory, not a pristine final holdout. Open-set thresholds cannot guarantee 5% error from small dependent calibration sets; do not publish a false-probability guarantee or suggest equipment replacement from acoustic inference alone. Frozen ELAAF v2.1 was not compared head-to-head on every labelled fault dataset.

## Next falsifiable experiments

1. Procure additional independent machines with verified fault mechanism, specimen ID, operating speed, load and microphone geometry.
2. Freeze all model selection, noise and abstention thresholds **before** external testing.
3. Stress-test sensor transfer, nuisance changes, known-fault retention at unknown rejection rates, and calibrated confidence including sample rejection.
4. Report per-machine macro-F1, class-level errors, healthy false alarm with CIs, unseen-fault false-accept and unknown-rejection recall.

Until external validation succeeds, the web prototype and research system stay distinct.
