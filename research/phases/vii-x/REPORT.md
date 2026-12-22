# Echo-Load VII-X | What transfers between bearing test rigs?

22 December 2026 · Exploratory analysis · Research only

**Decision.** Keep the fault classifier out of production. On the same 27 direct-microphone fault recordings, the normalized envelope SVM correctly identified the defective element 22 times when trained on other AHU bearings, 22 times with the other AHU microphone setup, and only 4 times when trained outside AHU. Neither audio representation beat the speed-only control on a separate test of where a bearing was installed.

## 1. Matched fault-only AHU experiment

We revisited previously exposed data. The original [VII-W/Online study](../vii-w-online/REPORT.md) included healthy recordings only in its four-class external task. Comparing that score directly with three-class within-rig results mixed two changes. Here all columns use exactly the same defective test files within each row. The task is to identify a damaged ball, inner race or outer race given a known fault. Each class has nine test files.

| Test microphone and feature set | Same microphone, other bearings | Other microphone, other bearings | External training, 3 classes | Original external model, 4 classes on same faulty files |
|---|---:|---:|---:|---:|
| Direct, hybrid | 19/27 | 18/27 | 9/27 | 8/27 |
| Direct, envelope | 22/27 | 22/27 | 4/27 | 4/27 |
| Mirror, hybrid | 19/27 | 16/27 | 8/27 | 9/27 |
| Mirror, envelope | 23/27 | 22/27 | 9/27 | 6/27 |

- The direct and mirror channels observe the **same nine defective bearings** at 600, 900 and 1200 RPM. Each of nine internal folds excludes all speeds of the test bearing and fits on 24 recordings of eight other bearings. The microphone switch is an additional post-hoc control. Neither channel supplies independent replication.
- The three-class external fit uses 48 source files, 16 per class, after removing healthy training examples from the original 24 FSTF and 45 Ottawa files. It refits the scaler and SVM using sources alone. No AHU data enter either external fit. The original 69-file fit reproduced both feature hashes and all four external prediction lists. Separate internal fits reproduced both original direct-mic prediction lists.
- We reused the first two seconds, 16 kHz resampling, 46-dimensional spectrum plus envelope features or 18-dimensional normalized envelope shape, training-only standardization and a class-balanced RBF SVM with C = 2 and gamma set to scale. These are research SVMs. No ELAAF v2.1 performance gain was measured.
- A constant prediction gets 9/27 in this balanced three-class task. The external hybrid called 23/27 direct signals outer race and missed all nine inner-race faults. The external envelope got **zero of nine bearings right at all three speeds** on each microphone. Its same-mic fits got six of nine direct and seven of nine mirror bearings right at all speeds.
- Matching labels and switching microphones within AHU did not account for the external gap. Rig, speed, load, damage preparation, source composition and acquisition conditions remain confounded. This design cannot isolate which causes the gap. The original four-class models still flagged all three recordings of one healthy reference per microphone. The three-class task cannot estimate healthy false alarms.

[Paired predictions, source feature hashes, confusion matrices and macro-F1](matched_result.json) · [Code](matched.py) · [AHU source](https://github.com/Lab-of-AMFD/AHU-Parabolic-Acoustic-Mirror-Bearing-Dataset) · [FSTF](https://doi.org/10.17632/n9y9c7xrz3.1) · [Ottawa](https://doi.org/10.17632/y2px5tg92h.5)

## 2. Bearing position on MAFAULDA

[UFRJ's experiment](https://www02.smt.ufrj.br/~offshore/mfs/page_01.html) places a faulty bearing between motor and rotor (underhang) or beyond the rotor (overhang). This supplies actual installed-position labels. The authors describe a single defective bearing per damaged element, reused across positions. The ambiguous cage_fault directory was excluded. This test cannot establish robustness across multiple bearings with the same damage or identify a failure mechanism such as pitting versus wear.

We used 32 original CSVs at zero added imbalance. For both ball and outer-race faults and both positions, we selected the nearest filename speed to each of eight bins from 900 to 3000 RPM in steps of 300, with a 150 RPM limit. Actual speeds differ within bins. The underhang subset overlaps VII-U. Only microphone column 8 enters the audio models, using the first two seconds of each 5-second 50 kHz recording with the VII-U extractor. For each of 16 folds, both positions at one bin and fault type are tested together. Training uses only the other fault type at the other seven bins (14 recordings). The same scaler and SVM settings apply to the single nominal RPM feature control. The exact RPM is never an audio input.

| Input | Correct | Ball test | Outer-race test | Both positions correct in a pair |
|---|---:|---:|---:|---:|
| Hybrid | 16/32 | 7/16 | 9/16 | 2/16 |
| Envelope | 16/32 | 8/16 | 8/16 | 1/16 |
| Filename RPM alone | 16/32 | 8/16 | 8/16 | 0/16 |

All three tied a constant-position rule. Equal totals do not imply identical predictions. The hybrid gave both recordings the same position in 12 of 16 pairs, and the envelope did so in 14 pairs. This is a negative result for these representations and splits. It cannot show whether a different sensor placement or algorithm would succeed.

[Selected paths and original SHA-256 values](position_manifest.json) · [Predictions](position_result.json) · [Sampling](position_data.py) · [Test](position.py)

## 3. One MCAD file decoded

The per-file link returned HTTP 403. The publisher's public versioned dataset ZIP supported byte ranges. We retrieved just the selected member, verified the original 235,945,353 bytes against the VII-W/Online catalogue SHA-256 and parsed the XML directory and little-endian float32 blocks. A separate fetch using the packaged range reader produced identical output. The file is **nm1000r-0-32Khz.1.bkc**, a normal bearing at nominal 1000 RPM and zero load.

| Channel | Stored units | Samples | RMS |
|---|---|---:|---:|
| 1 | V | 19,660,800 | 0.00034605 |
| 2 | Pa | 19,660,800 | 0.017660 |
| 3 | Pa | 19,660,800 | 0.012235 |

All three signals were finite and nonconstant at 32,768 Hz for 600 seconds. Mean absolute steps at 4096-sample block boundaries were 0.996–1.012 times the overall mean step. This is a continuity check. No vendor CSV or independent calibration comparison was available. The reader is restricted to this one verified file. The other 224 files remain untested. Five consecutive chunks of the same run must stay together. No accuracy metric comes from this acquisition check.

[Decode measurements and per-channel hashes](mcad_result.json) · [Python reader](mcad.py) · [Xu et al., normal bearing v1, CC BY 4.0](https://doi.org/10.17632/j99rf8rsrz.1) · [Dataset article](https://doi.org/10.1016/j.dib.2026.112919) · [BKC layout reference, tekniskakustik/readbkc](https://github.com/tekniskakustik/readbkc/tree/0c48b22dafe3d31686dd68c3cb5803f76ae1651c)

## Decision for VII-Y

Build a common registry that keeps paired channels, repeated speeds and neighboring chunks together. Record lab, rig, installed position, physical specimen, failed element, mechanism, load, RPM, original session and file digest. Mark unknown IDs explicitly. Separate the exposed development datasets from a genuinely new rig before any tuning. Prioritize independent healthy and defective specimens at each position over additional windows from the same bearing. A supervised lab collection remains necessary if public sources cannot meet that requirement.

[Reproduction instructions](README.md)
