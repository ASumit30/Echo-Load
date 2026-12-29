# Echo-Load VIII Online — anomaly transfer and simulation

29 December 2026 · Research only · No deployment recommendation

## Decision

The frozen specialist-fusion audit detects none of the 112 fault-labelled IM-VACD recordings at its source-calibrated threshold. The FFT kNN and log-Mel autoencoder baselines detect all 112, but alarm on all 16 IM-VACD normal recordings. Neither outcome is suitable for a practical alarm.

The pre-existing extended-rank calibration is a limited research lead. With the pump source model on the separate BLDC dataset it alarms on 10/14 propeller-fault recordings and 0/22 healthy recordings, but also detects **0/7** bearing-fault recordings. The propeller data involve only two motor IDs. This does not establish industrial performance or reliable bearing detection.

The implementation tested is the recovered Phase VII-K audit of experiment 009, not proof that every proposed ELAAF v2.1 component was evaluated.

## Locked method and source check

The [original plan](PREREGISTRATION.md), [sample-rate amendment](AMENDMENT.md), [seven-condition extension](EXTENSION_PLAN.md) and [BLDC plan](BLDC_PLAN.md) were committed before their respective target audio analyses. The IM-VACD sample-rate amendment followed discovery of conflicting file metadata. It was committed after displaying the first two samples of one selected recording but before target feature extraction or predictions. The expanded fault and BLDC plans followed observation of the initial bearing test; they retain every fixed model and threshold and are exploratory follow-ups, not a blind final study.

The source data are the previously studied DCASE fan and pump subsets. For each family, fit on 24 normal recordings from IDs 00, 02 and 04, use 12 other normal recordings for score normalization and 12 for threshold calibration, then compare the 16 source recordings from ID 06 with the frozen audit. All 32 held-out source recordings reproduced the frozen H/E raw scores, fused scores and alarm flags at numerical tolerance 1e-10. This is a regression check on known data, not a new source-domain evaluation. The third-party corpus is checked against the Phase 3 and VII-K SHA-256 values. The audit's specialist features and scaling are unchanged.

All methods use 12 calibration normals per source family. The nonrandomized split-conformal threshold at alpha=.10 is the calibration maximum with strict `score > threshold`. Alpha=.05 produces an infinite cutoff because the minimum p-value is 1/13; zero alarms at 5% would therefore not demonstrate reliability. Exchangeability assumptions needed for a nominal conformal guarantee are not established across these domains.

## IM-VACD — seven fault labels

[IM-VACD v2](https://doi.org/10.17632/yc8yhg5xjd.2) supplies 128 selected original CSV files: 16 normal recordings and 16 for each of seven labelled fault conditions, using two Samsung phones, four indexed speed settings and two loads. No target recording is used to fit or calibrate a model. The 16 normals are reused for all condition comparisons. All 128 file hashes match the frozen VII-Y v2 reserve. The extended six-fault plan was recorded after the original 32-file bearing evaluation.

| Training source and method | Fault-labelled recordings alarmed | Normal recordings alarmed |
|---|---:|---:|
| Fan, frozen | 0/112 | 0/16 |
| Fan, extended rank | 84/112 | 9/16 |
| Fan, robust log | 99/112 | 12/16 |
| Fan, FFT kNN | 112/112 | 16/16 |
| Fan, log-Mel autoencoder | 112/112 | 16/16 |
| Pump, frozen | 0/112 | 0/16 |
| Pump, extended rank | 40/112 | 3/16 |
| Pump, robust log | 94/112 | 10/16 |
| Pump, FFT kNN | 112/112 | 16/16 |
| Pump, log-Mel autoencoder | 112/112 | 16/16 |

The counts combine repeated speeds, loads and phone observations. They do not count independent machines. The source describes eight motors; motor identity and condition may be confounded. This experiment cannot tell whether a score reflects a fault or differences between particular machines. Both autoencoders hit the training limit of 50 iterations and emitted convergence warnings. They are the original research implementation, not an official DCASE leaderboard model.

For the preregistered 32-file normal-versus-bearing subset only, the fan FFT model has AUROC 0.918 and the pump FFT model 0.906. Both still alarm on 16/16 normal and 16/16 bearing-labelled recordings at source-calibrated thresholds. AUROC measures ordering and does not tell us that a deployed threshold works. The fan frozen rank gets AUROC 0.531, zero hits and zero false alarms. Each file, threshold, score, phone and speed/load stratum is recorded in [primary results](results.json) and [extension results](extension_results.json).

For pump extended-rank, the seven condition-specific detections out of 16 are bearing 7, bowed rotor 3, broken rotor bars 9, misalignment 5, unbalance 7, stator winding 5 and voltage unbalance 4. The common normal reference yields 3 false alarms out of 16 for each comparison. These counts share the same normal observations.

### Sampling-rate discrepancy

The dataset page describes 42,000 Hz and 420,000 samples. Each selected CSV instead declares an acoustic setting of 44,100 Hz and reports a file-specific estimated rate. In the original 32-file subset those reported rates span approximately 42,934–44,998 Hz. The primary experiment uses the 44,100 Hz setting and the central two-second window. The [amendment](AMENDMENT.md) prespecified a sensitivity run using each reported rate rounded to the nearest hertz. The pump extended-rank results remain 7/16 hits and 3/16 false alarms, although two individual alarm decisions change. For fan extended-rank, the alternative changes seven alarm decisions and yields 12/16 hits and 8/16 false alarms instead of 10/16 and 9/16. This illustrates sensitivity to the acquisition interpretation. The provider-reported rates are not independently measured clock ground truth.

The original 32 files produced zero resampling clip events. The 96 additional fault files produced five clipped output samples in three recordings; the count and raw record identity are included in [extension results](extension_results.json). The original audit searches for rotational frequencies only from 29 to 41 Hz. IM-VACD's speed settings include lower values. There is no independently verified shaft-speed reference here, so no RPM accuracy result is claimed.

## BLDC — second external source

[BLDC sound data v1](https://doi.org/10.17632/j4yr5fmhv4.1) has 22 normal, 14 propeller-fault and seven bearing-fault original recordings. Every WAV matched a provider SHA-256. All are stereo and the first channel is used. Forty-two headers report 16 kHz and one healthy M1 file reports 44.1 kHz despite the provider page's 16 kHz description. Resampling used the individual WAV header. No clipped output samples were observed.

| Source-trained model | Propeller alarms | Bearing alarms | Normal false alarms | Propeller score higher in matched pairs |
|---|---:|---:|---:|---:|
| Fan, frozen | 0/14 | 0/7 | 0/22 | 5/14, 9 ties |
| Fan, extended rank | 13/14 | 4/7 | 5/22 | 14/14 |
| Pump, frozen | 0/14 | 0/7 | 0/22 | 8/14, 6 ties |
| Pump, extended rank | 10/14 | 0/7 | 0/22 | 13/14, 1 tie |
| Pump, robust log | 11/14 | 2/7 | 2/22 | 14/14 |
| Pump, FFT kNN | 14/14 | 7/7 | 22/22 | 1/14 |
| Pump, log-Mel autoencoder | 14/14 | 7/7 | 22/22 | 0/14 |

Matched pairs are based on the same published M1 or M2 folder name and speed filename for normal and propeller condition. They comprise only two motor IDs and have not been independently verified as the same physical unit before and after damage. The seven bearing files all have M4 IDs without an M4 normal file, so the bearing result is confounded with motor identity. The extended-rank pump model ranks the propeller condition above normal for 13 pairs, ties one, and changes from no alarm to alarm in ten pairs. It misses all seven M4 bearing files. Full comparisons, pairs and original hashes are in [BLDC results](bldc_results.json).

## Journal-bearing rig — anomaly and RPM feasibility

The public [journal-bearing dataset](https://doi.org/10.17632/x2hrn4vfrt.1) contains a motor-pump rig, two sound-pressure channels and a recorded RPM channel. The 6,839,552,868-byte archive matched the provider's SHA-256. We selected ten fixed-speed TDMS recordings by filename: two `Normal` and eight with `0p` prefixes. The latter are **provisionally** treated as faults based on the provider's description. The individual numeric codes and exact physical specimen identities were not independently verified. The provider describes faults at bearing B only.

One central two-second interval from each of the two microphones yields 20 correlated acoustic windows from ten original recordings on one rig. The Pa-to-PCM gain of 0.1 was fixed after normal-file metadata were inspected. It is not verified as equivalent to the DCASE microphone scale, and no samples clipped under this chosen gain. These assumptions limit alarm comparisons. See the [frozen journal plan](JOURNAL_PLAN.md) and [per-window results](journal_results.json).

| Source model | Acoustic channel | Provisional fault alarms | Normal alarms |
|---|---|---:|---:|
| Fan, frozen | ai2 | 0/8 | 0/2 |
| Fan, extended rank | ai2 | 1/8 | 0/2 |
| Fan, extended rank | ai3 | 2/8 | 0/2 |
| Pump, frozen | ai2 and ai3 | 0/8 each | 0/2 each |
| Pump, extended rank | ai2 and ai3 | 0/8 each | 0/2 each |
| Pump, FFT kNN | ai2 and ai3 | 8/8 each | 2/2 each |

These tiny counts are feasibility observations, not population sensitivity or false-alarm estimates. The channel names do not establish microphone-to-bearing location. A dataset with faults only at B cannot show whether the model can distinguish an A fault from a B fault.

The TDMS RPM channel was aligned to the acoustic window using recorded start timestamps. Compared with the recorded RPM reference, the original 29–41 Hz search behaves very differently across the two labelled speed settings:

| File group | Recorded RPM range | Mean absolute percentage error | Estimates within 2% |
|---|---:|---:|---:|
| Speed7, five files × two channels | 1,406.8–1,456.3 | 37.9% | 0/10 |
| Speed10, five files × two channels | 1,775.1–1,784.2 | 1.3% | 9/10 |

The two channel views are paired and the ten files are from one rig. RPM is the dataset's recorded channel, not independently calibrated tachometer ground truth. The lower group lies outside the search interval of approximately 1,740–2,454 RPM. Across all 20 windows the descriptive mean absolute percentage error is 19.6%. This is a focused failure case, not a population RPM accuracy estimate.

The first execution independently centered acoustic and RPM windows. Before examining its results, the implementation was corrected to use the TDMS start timestamps. Comparing the two runs showed no alarm changes and a maximum RPM error change below 0.0005 percentage points. The timestamp-aligned version is the reported result.

## Synthetic stress test

Eight deterministic seeds; for each, 24 healthy fit signals, 12 healthy reference and 12 healthy calibration signals. Each scenario uses 40 normal and 40 fault waveforms per seed. The counts below aggregate 320 generated normal and 320 generated fault waveforms per scenario. Generated recordings and repeats are correlated through the scenario and do not represent independent real machines.

| Scenario | Method | Mean AUROC | Fault alarms | Normal alarms |
|---|---|---:|---:|---:|
| Matched synthetic speed | Frozen | 0.888 | 120/320 | 27/320 |
| Matched synthetic speed | Extended rank | 0.987 | 295/320 | 32/320 |
| Shifted synthetic speed | Frozen | 0.500 | 120/320 | 120/320 |
| Shifted synthetic speed | Extended rank | 0.501 | 320/320 | 320/320 |
| Shifted synthetic speed | FFT kNN | 1.000 | 320/320 | 320/320 |
| New synthetic impact pattern | Frozen | 0.881 | 113/320 | 19/320 |
| New synthetic impact pattern | Extended rank | 0.948 | 275/320 | 25/320 |

The simulation demonstrates a specific threshold failure under the constructed speed shift: the extended-rank and FFT models alarm on every synthetic normal recording even though FFT ranks the simulated fault above normal. The shift is from 32–38 Hz during training to 18–24 Hz at test. Signal design uses controlled tones, noise and artificial impacts. It does not estimate real machine accuracy. Full per-seed values and robust-log/feature-kNN results are in [simulation results](simulation_results.json).

## What remains unresolved

- No independent fleet-level sensitivity or false-alarm estimate, or validated final holdout.
- No inference of which installed bearing is faulty, no verified fault mechanism classification, no reliable acoustic RPM estimate, and no field testing.
- The healthy and faulty source recordings represent limited devices and may be confounded. Keep all dependent recordings together in future splits.
- The original ELAAF rank threshold continues to saturate. Repairing the score range improves the ability to alarm but can introduce excessive false positives under source-to-target changes.
- The official MIMII DG bearing ZIP returned HTTP 403 in this environment. It has not been benchmarked. The [dataset assessment](DATASETS.md) lists other opportunities and restrictions.

Twelve offline tests passed. The full primary, extended, BLDC and journal pipelines each reproduced their result file byte-for-byte on the same environment. The simulation also replayed byte-for-byte. The [README](README.md) gives commands and explicitly identifies the target sample-rate amendment and data requirements.
