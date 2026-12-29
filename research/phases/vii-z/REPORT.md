# Phase VII-Z — Acoustic transfer with shaft-order features

29 December 2026. Exploratory research on previously examined datasets. The Phase VII-Y source split and this phase's [frozen protocol](PREREGISTRATION.md) were committed before the evaluation in commit `d8b652990bfdc1c690e006c803daa4e4c133a0d5`.

The order candidate identified 14 of 27 MCAD recordings correctly. It also correctly identified only one of nine MCAD inner-race faults and one of 21 AHU recordings per microphone. This is insufficient for diagnosis or deployment. All three AHU healthy recordings per microphone come from one healthy reference. MCAD's nine runs per class have no established independent bearing count.

## Controlled comparison

The target classes are normal, inner-race fault and outer-race fault. The same 58 FSTF and Ottawa fitting files, 42 AHU development recordings and 27 MCAD transfer recordings are used for every method. All recordings match the VII-Y original hashes. Both AHU microphone arrangements are reported separately. They observe the same bearings. Only channel 2 is used for MCAD, one first two-second window and one prediction per selected run. No target recordings contribute to fitting or scaling.

| Method | Inputs | AHU direct | AHU mirror | MCAD | MCAD macro-F1 | MCAD normal false alarms |
|---|---|---:|---:|---:|---:|---:|
| Frozen hybrid representation | Audio | 10/21 | 9/21 | 10/27 | 0.237 | 9/9 |
| Frozen envelope representation | Audio | 4/21 | 5/21 | 10/27 | 0.347 | 4/9 |
| Envelope order bands | Audio + supplied RPM | 1/21 | 1/21 | 14/27 | 0.483 | 4/9 |
| Hybrid plus order bands | Audio + supplied RPM | 1/21 | 0/21 | 12/27 | 0.348 | 9/9 |
| Speed-only control | Supplied RPM | 9/21 | 9/21 | 9/27 | 0.167 | 9/9 |

All use StandardScaler and class-balanced RBF SVM, C=2 and gamma=scale, trained only on source data. The frozen representations match the existing VII-S feature function in regression tests. The models are refitted on the new three-class split, so their results differ from the original four-class VII-X models. The acoustic candidates use no RPM. The order candidates use metadata supplied RPM, which is not guaranteed available in real use. Speed-only performance reflects class imbalance in AHU, and predicts inner for all 69 target recordings. No thresholds were calibrated and no probability or abstention claims are made.

### MCAD class detail

Rows are actual classes and columns are predictions in order normal, inner, outer.

| Method | Normal | Inner | Outer |
|---|---|---|---|
| Hybrid | 0, 1, 8 | 0, 1, 8 | 0, 0, 9 |
| Envelope | 5, 1, 3 | 5, 1, 3 | 2, 3, 4 |
| Order | 5, 2, 2 | 8, 1, 0 | 0, 1, 8 |
| Fusion | 0, 3, 6 | 2, 3, 4 | 0, 0, 9 |

On MCAD, the order method classified more recordings correctly than the hybrid baseline (14 versus 10) on this fixed sample. It called eight of nine inner faults normal and raised four alarms on nine normal runs. The hybrid raised alarms on all normal MCAD runs. The fusion candidate raised alarms on all normal MCAD runs and failed all 18 AHU fault recordings per microphone. These comparisons do not demonstrate robust improvement or statistical significance. A run is not known to be an independent physical bearing.

For order features, MCAD results by RPM are 4/9 at 800, 5/9 at 1000 and 5/9 at 1200. By load they are 4/9 at 0%, 4/9 at 15% and 6/9 at 30%. Per-class recall, full confusion matrices, all methods' strata and original-file hashes are in [results.json](results.json). These tiny strata share equipment, so they are descriptive.

## Feature and physics scope

The order representation computes the envelope spectrum after the same 700–6500 Hz filter as VII-S, aggregates into 24 fixed bands between 0.5 and 20 times shaft frequency, and standardizes the bands within each recording. Fusion concatenates the 24 order values with the 46 frozen hybrid values before fitting. No geometry is assumed. The separate bearing-frequency utility implements BPFO, BPFI, BSF and FTF for explicitly supplied geometry. It was tested against hand-computed values. It did not supply features in this evaluation because compatible, trustworthy bearing geometry across the four datasets was not established.

The standard characteristic-frequency equations depend on rolling-element count, rolling-element diameter, pitch diameter, contact angle and shaft speed. They describe idealized frequencies and do not by themselves establish a diagnosis. See the [SKF spectrum-analysis guide](https://cdn.skfmediahub.skf.com/api/public/0901d1968024acef/pdf_preview_medium/0901d1968024acef_pdf_preview_medium.pdf) and [MCAD dataset article](https://doi.org/10.1016/j.dib.2026.112919).

## Reliability and limitations

All six tests passed, including comparison with the earlier frozen audio features and the full MCAD channel hashes for the VII-X reference recording. Re-running the entire experiment in the same environment reproduced the results JSON byte-for-byte. This replay is computational verification, not an independent replication. Exact versions and every original prediction are recorded.

The 27 MCAD transfer files and AHU data were previously inspected, and MCAD file identity, fault labels and signal quality were known before this protocol. This is therefore not blind testing. Exact specimen reuse and independence of source populations are unresolved. AHU's recordings come from nine defective bearings and one healthy reference, and its two channels are paired. No class significance test, calibrated probability, known-fault threshold, unseen-fault rejection, true RPM estimation, installed-component localization, compound fault classification or industrial validation was performed.

The original ELAAF v2.1 is an anomaly detector, and these are multiclass SVMs. The comparison cannot establish superiority over ELAAF. Preserve the failure finding and proceed to new independent-bearing recordings and a pre-specified holdout before tuning or deployment.

[Reproduction instructions](README.md) · [Source](experiment.py) · [Tests](test_experiment.py)
