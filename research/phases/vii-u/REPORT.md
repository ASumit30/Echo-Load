# Echo-Load — Phase VII-U Scientific Research Report

**Date:** 21 December 2026. **Status:** Prospective third-laboratory evaluation completed, failed generalization. Production integration **prohibited**.

## Question and preregistration

Prior Phase VII-T had shown that candidate envelope-spectrum normalization improved some *post-hoc* cross-laboratory comparisons, but source-only model selection did not reliably transfer. The prospective Phase VII-U question is whether **two source-trained representations** identify known bearing faults in a third acquisition environment without model or threshold tuning. The base protocol was committed to GitHub before third-source research (`192f7a05df5cdf73ba460a9c2cefb0565f885a3f`), and the exact MAFAULDA recording selection was frozen before any waveform access (`6b1f99be644a3fba4fa454477d08fb4399c50eb1`). No test-label feedback was used to modify the two fitted models.

## Data provenance and raw measurements

**Source training only:**
- FSTF rolling-bearing microphone recordings, DOI [10.17632/n9y9c7xrz3.1](https://doi.org/10.17632/n9y9c7xrz3.1): 24 source recordings across the four shared labels. Original dataset ZIP SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d`.
- Ottawa UORED-VAFCLS microphone-only recording channel 2 (zero-based index 1), DOI [10.17632/y2px5tg92h.5](https://doi.org/10.17632/y2px5tg92h.5): 45 source recordings, 15 bearings, raw MATLAB SHA-256 checked individually against official catalog. Ottawa's ball-fault recordings use a different documented load from its other labels; training may be confounded.
- Frozen source extractor SHA-256 `d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a`.

**Third-laboratory target, testing only:**
- [MAFAULDA, Federal University of Rio de Janeiro](https://www02.smt.ufrj.br/~offshore/mfs/page_01.html), original hardware microphone (Shure SM81). Original CSV: 250,000 rows at 50 kHz, 8 columns; microphone only col8. Official normal.zip and underhang.zip, accessed using HTTP Range, without downloading/repacking full 13 GB.
- Eight preregistered target RPM bins 900, 1200, 1500, 1800, 2100, 2400, 2700 and 3000 per class; selected nearest original filename with absolute deviation <=150 RPM, lexicographical ties, and no duplicate. Result: 8 healthy, 8 outer-race, 8 rolling-element, and 8 **provisionally mapped** inner-race recordings (32 total). Largest RPM-bin deviation ~40.224 RPM. All 32 original CSV files had exactly 250,000 rows and were read to their 100,000th microphone-channel sample; their individual SHA-256 values appear in `results_measured.json`.
- The archive's `underhang/cage_fault/0g` directory cannot unambiguously establish *inner-race* ground truth. MAFAULDA's official explanatory text describes *inner track* faults, while its archive uses `cage_fault`. A [third-party analysis](https://github.com/tzarcrept/bearing-fault-detection#bearing-label-check-cage_fault--inner-race) proposes inner-race mapping using bearing characteristic frequencies and hardware specifications, but this is not equivalent to independently verifying the physical specimen. Therefore the **four-class results have uncertain inner-class labels**. We additionally report unambiguous healthy/outer/ball results and retain the original folder name in the per-file predictions.
- MAFAULDA is publicly downloadable; an explicit redistribution license was not established. No raw audio is redistributed by this research package.

## Fixed preprocessing and models

For each source recording use original frozen VII-S first-two-second mono microphone signal, RMS-normalized. Resample source 44.1k/42k to16k as in VII-S and target 50k→16k using rational polyphase 8/25. Features are 28 Welch FFT log-energy bands (20–7,500 Hz) and 18 envelope log-energy bands (4–600 Hz). Other channels and file metadata are never included as model features.

The two preregistered, target-independent models were fitted to 69 source recordings **before extracting the 32 target waveforms**:

1. **Frozen hybrid:** concatenated FFT+envelope (46 dimensions). Source feature-matrix SHA-256 `87abbdcfffaab1d87c95827e63b5d6cd74a9869a0c7309f662a54ba58327661b`.
2. **Envelope shape:** each recording's 18 envelope log-power values standardized by its own band mean and standard deviation +1e-6. Source feature-matrix SHA-256 `7db05bdf5efb90bc6d1b9f53f0fdc05991139c3e0f87461deb5cd5f8c05d8428`.

Both use scikit-learn `make_pipeline(StandardScaler(), SVC(C=2,gamma='scale',class_weight='balanced'))`. The target source was not involved in fitting, model selection, calibration or changing hyperparameters.

## Results — first preregistered test

**Primary 4×4 table** uses class order [healthy, inner (provisional), outer, ball]. Rows = reference folder class, columns = model output.

| Model | Correct /32 | Accuracy | Macro-F1 | Balanced accuracy | Healthy FP/8 |
|---|---:|---:|---:|---:|---:|
| Frozen hybrid | 7 | 0.21875 | 0.1740 | 0.21875 | 4 |
| Envelope shape | 7 | 0.21875 | 0.1239 | 0.21875 | 2 |

**Frozen hybrid confusion matrix:**

```text
         pred healthy  inner  outer  ball
healthy        4         1     0      3
inner*         5         1     0      2
outer          4         1     0      3
ball           4         2     0      2
```

**Envelope-shape confusion matrix:**

```text
         pred healthy  inner  outer  ball
healthy        6         2     0      0
inner*         7         1     0      0
outer          6         2     0      0
ball           7         1     0      0
```

`inner*` is a disputed mapping of `cage_fault`. Both models identified **zero of eight outer-race faults**, and the envelope-shape model identified **zero rolling-element faults**. The candidate's lower healthy false-alarm count is accompanied by systematic predictions of *healthy* for 26/32 recordings, including damaged bearings.

**Unambiguous three-folder control** (healthy, outer race, ball; no retraining or changing model classes): each model correctly classified **6/24**, accuracy **25.0%**. Four-class model predictions of `inner` were treated as incorrect for this control. The score is still insufficient for fault recognition.

A flat 25% reference is merely the expected random-label accuracy of a balanced four-class problem; it is **not** a formal statistical test or calibrated benchmark. With eight target recordings per putative class and likely one physical defective specimen per fault type, the results have substantial uncertainty and cannot support field accuracy estimates.

## Interpretation and decision

The preregistered third-source result **does not replicate** the selective Phase VII-T envelope improvements. There is no evidence that the candidate can identify defective bearings reliably across unseen laboratories. Sound-only diagnosis remains sensitive to acquisition environment, motor speed, rig loading, microphone response and source-specific artifacts. Target speed ranges up to 3,000 RPM while source training includes lower-speed regimes, adding another domain-shift challenge. Our interpretation must not confuse that with machine-independent fault discrimination.

**No new algorithm was selected or approved.** Both models are research baselines only. The MAFAULDA data now cease to be a pristine holdout for any future tuning. An engineering follow-up requires independent specimen-level labels and synchronized acoustic/vibration/RPM ground truth collected under documented conditions, ideally via multiple microphones and different defective specimens. Once locked, a new diagnostic model needs **another** untouched external test.

## Reproducibility and scope

The initial experiment executed on all SHA-recorded files and the unmodified source-trained models; eight offline unit tests passed for the packaged Python runner. An independent end-to-end execution of the repackaged runner **has not yet been established** unless its execution log is separately appended. Full per-record predictions and original CSV SHA-256 digests are saved in `results_measured.json` in the GitHub research branch. Raw third-party data, main branch, Vercel and production website remain untouched.

## Descriptive speed-range breakdown (post-hoc subgroup; not a separate benchmark)

- In the four target speed bins at or below 1,800 RPM, each model classified **3/16** recordings correctly.
- In the four target speed bins above 1,800 RPM, each model classified **4/16** recordings correctly.
- This does not establish invariance to speed, but makes it clear that poor accuracy was **not confined solely** to target speeds outside much of the training range.

## Exact committed-code replay and gateway limitation

The GitHub-committed runner was imported in the isolated research environment and its source-only fitting and evaluation functions replayed on the previously verified raw-data features. It produced all original **64 per-record predictions**, both confusion matrices and identical training-feature hashes. A separate fresh-download subprocess was attempted, but the **official FSTF endpoint returned HTTP 502** (and repeatedly returned HTTP 200 with a JSON gateway-error body, rejected by checksum), so full new-download replay could not finish. See [REPLAY_STATUS.md](REPLAY_STATUS.md). No results were fabricated or substituted.
