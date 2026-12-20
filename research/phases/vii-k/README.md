# Echo-Load — Phase VII-K: calibration saturation
Research only | 20 December 2026

## Decision
A deterministic calibration-ceiling defect is reproduced and two isolated transformations remove its mathematical upper bound (for finite representable inputs). **Neither candidate demonstrates reliable detection or superiority.** Keep frozen ELAAF as the comparator; do not deploy either candidate. No website, GitHub branch or Vercel deployment changed.

## Provenance
Recovered ELAAF-audit.zip (Library ID libfile_c5171eca1a508191ab968f74663a38b5; SHA-256 8f28398ae3bc6cb9ccf90fe683ff0030949ee486c1900f008b1a261c6330b28f). All 28 internal hash checks passed. Frozen/ contains the unchanged original audit, including nine experiment scripts, logs, benchmark and MIMII runner. The original audit is an executable implementation of experiment 009, a specialist-fusion comparator, **not proof of validation of every proposed ELAAF v2.1 component**.

Recovered the exact Phase 3 WAV corpus from Library ID libfile_7a88c83e9de48191b7707ff91a2f3bf2 (111,304,601 bytes; SHA-256 a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41). Recomputed specialist features and raw kNN distances from all 256 original recordings for both durations. All individual WAV hashes match the audit and acquisition manifest. No raw audio redistributed. See frozen/README.md for data provenance and terms (derived metrics CC BY-NC-SA 4.0 per supplied manifest; official archive equivalence unverified).

All nine original scripts were also rerun in replay/ and their output logs matched the frozen logs byte-for-byte. These synthetic outcomes are not independent machine evidence. New candidates are tested on the real corpus, not tuned on synthetic results. The six MIMII archives were not used.

## Root cause
Given n healthy normalization distances, raw specialist distance d has score

    A(d) = -log((1 + n - searchsorted(sorted_ref, d, side='left'))/(n+1))

so the largest possible score is log(n+1). Max fusion has the same ceiling. For n=12, ceiling=2.564949357. The 95th percentile using 'higher' with 12 calibration values selects their maximum. Every fold at both durations had at least one calibration point at the ceiling (1–5/12 per fold), so threshold exactly equals ceiling. The strict rule score > threshold is impossible even for arbitrarily high raw anomaly distances. Regression reproduces this algebraically and the real data reproduce it empirically.

Changing > to >= is not a robust fix: it detects 12/64 anomalies and false-alarms on 13/64 normals at 2 s; at 10 s, 17/64 and 13/64 respectively. Retrospective diagnostic only, not a candidate.

## Candidate definitions
Both retain the original specialist features, training set, kNN and max fusion; only the normalization changes. Each specialist has independent healthy reference statistics.

* Extended rank: A(d) + max(d-max(ref),0)/max(1.4826*MAD(ref),0.01). The original scores are identical up to and including reference max; above it, the scores retain excess magnitude.
* Robust log: (log1p(d)-median(log1p(ref)))/max(1.4826*MAD(log1p(ref)),0.05). Continuous strictly increasing transform per specialist, avoids upper rank bound and compresses large distances.
* Both floor constants are engineering hypotheses selected without test-label optimization; not established optimal values. No candidate was selected based on test labels or promoted.
* Same legacy threshold, strict >, for direct comparison. Added split-conformal p-values (1 + count(cal >= score))/(m+1), with calibration separate from fitting and normalization. A finite deterministic threshold at alpha=0.05 requires m>=19, since smallest possible p=1/(m+1). At m=12, min p=1/13=7.69%. Thus strict nonrandomized conformal 5% yields infinite cutoff and no alarms; this is marked unavailable, **not success**. At alpha=.10, threshold is calibration maximum, hence same predictions as legacy max. Conformal marginal false-alarm control assumes exchangeability of calibration and future healthy scores conditional on fit/reference; unseen machine IDs can violate that assumption. No guarantee for these folds or deployed sensors. The legacy empirical 95% maximum should not be described as certified 5% FPR.

## Protocol
Eight leave-one-machine-ID-out folds (4 fan, 4 pump). Each family fold has 24 fit normals, 12 normalization normals, 12 calibration normals from the other three IDs, and 8 normal plus 8 anomalous test clips from the held-out ID. All sources are disjoint within each fold. Primary 2-second central crop and secondary 10-second analysis reuse the exact same recordings (not independent replication). No changes to split, features, kNN, speed search or fusion. Frozen raw H/E test scores, fused scores, alarm flags and thresholds match the previous audit in all 16 folds; numerical checks at 1e-10 tolerance. No AE retraining; baseline metrics quoted from the recovered audit.

All results are exploratory because the recordings had already been studied; not a pristine test set. Original audit baselines are research implementations, not official DCASE leaderboard results.

## Results (legacy threshold; identical to conformal 10% here)

| Duration | Method | Macro AUROC | Standardized pAUC (FPR <= .1) | Hits/64 | False alarms/64 |
|---|---|---:|---:|---:|---:|
|2 s|Frozen|.466797|.507895|0|0|
|2 s|Extended rank|.476562|.523026|4|3|
|2 s|Robust log|.464844|.514803|5|4|
|10 s|Frozen|.532227|.523355|0|0|
|10 s|Extended rank|.528320|.523026|3|5|
|10 s|Robust log|.568359|.564145|4|5|

Primary extended rank sensitivity 6.25%, FPR 4.69%; robust log sensitivity 7.81%, FPR 6.25%. In the secondary duration, extended rank 4.69% / 7.81%, robust log 6.25% / 7.81%. A numerical increase in healthy false alarms cannot be ignored. Sample resolution per ID is 12.5 percentage points for both sensitivity and FPR.

Mean distinct test score levels per ID increased from 6.5 to 8.625 (extended rank) and 16 (robust log) in 2 s, and from 6.75 to 9.5 and 16 in 10 s. This shows reduced quantization and restored dynamic range, not better detection. All eight thresholds finite for legacy policies; all eight infinite for conformal 5%.

Original audited log-Mel AE AUROC .619 (2 s), .623 (10 s); FFT kNN .561/.564. Neither candidate beats the AE at either duration. Robust log nominally exceeds frozen and FFT on 10 s but this is not a validated advantage.

Paired macro AUROC deltas vs frozen, descriptive 95% percentile intervals from 20,000 fixed-prediction resamples of four IDs within each family (seed 42):
| Duration | Candidate | Delta | 95% interval | IDs won / tied |
|---|---|---:|---|---|
|2 s|Extended rank|+.00977|[-.00195,+.02734]|3 / 3|
|2 s|Robust log|-.00195|[-.04492,+.04688]|3 / 0|
|10 s|Extended rank|-.00391|[-.01172,+.00195]|1 / 5|
|10 s|Robust log|+.03613|[-.00684,+.08594]|4 / 0|

All intervals include zero. Training folds overlap and no retraining in bootstrap; intervals are descriptive, not independent-machine population inference. No superiority established. Target AUROC .95, pAUC .80 and sensitivity .90 remain unmet. No new RPM/load inference evaluation.

## Reproduction

Python 3.12.16; pinned dependencies in frozen/requirements.txt. From this directory:
```sh
python -m pip install -r frozen/requirements.txt
(cd frozen && sha256sum -c SHA256SUMS)
python -m unittest -v
python run.py /path/to/Echo-Load-Phase-3-WAV-Corpus.zip --out rerun
```

Run compares against frozen stored predictions while recomputing all raw specialist features. CSVs include development scores, per-fold metrics, individual test predictions, checks and paired intervals. Compare rerun CSVs with results/. The complete original synthetic replay can be executed in a separate copy (replay.sh writes logs):
```sh
mkdir replay_local
cp -r frozen/scripts frozen/replay.sh replay_local/
(cd replay_local && bash replay.sh)
diff -r frozen/logs replay_local/logs
```

## Next gate
1. Preserve this frozen comparator and preregister candidate parameters before accessing untouched MIMII test partitions. Do not optimize/test on the same clips.
2. Increase independent healthy calibration examples, document cross-ID shifts, and validate false alarms per target ID and SNR. N>=19 is a mathematical minimum under exchangeability, not a sufficient practical sample size. Prefer hundreds of independent healthy examples across multiple machines and operating regimes; block repeated/overlapping clips.
3. Run the verified six-archive benchmark and evaluate candidates with the same held-out IDs, recording assignments and SNR-specific models. Verify cross-SNR duplicates independently. MIMII is still pending.
4. Investigate adaptive rotational frequency and feature relevance; leave normalization fixed while ablating harmonic and transient components. A threshold repair cannot correct weak ranking. Evaluate against stronger baselines on untouched recordings.
5. Publish calibration failure and negative candidate results honestly. Advance neither candidate to production without independent validation.
