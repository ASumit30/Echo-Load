# Echo-Load Phase VII-U — PRE-REGISTERED THIRD-SOURCE EVALUATION
**Frozen before third-source search or source-data inspection:** 21 December 2026 (IST).
**Parent research head:** `23a5f617a1338d729c09a371f1c96a4c9feb1cf7`.
**Status:** Preregistration, research only; NOT production.

## Research question
Can a microphone-only model trained on two already-used source laboratories (FSTF and Ottawa) identify four bearing states on an **independent third acquisition source**? A new target cannot be treated as a pristine holdout if its labels or recordings were previously used for model selection. Prior phase VII-P inspected the four-file Fei Xin/Figshare archive; **that archive is excluded from claims of untouched validation**.

## Sources, labels and acceptance criteria
- Source training: FSTF v1 DOI `10.17632/n9y9c7xrz3.1`, 24 microphone recordings (6 per shared class, two acquisition configurations, three speed groups); original ZIP SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d`.
- Source training: Ottawa UORED-VAFCLS v5 DOI `10.17632/y2px5tg92h.5`, exactly 45 raw microphone recordings covering 15 physical bearings, excluding five cage-fault specimens; individually verify official file SHA-256.
- Four target classes: `healthy`, `inner`, `outer`, `ball` (rolling-element). Only mappings directly supported by source metadata, never infer from frequency peaks or filename guesses.
- Third source must be recorded by an independent organization or rig, not a copy of FSTF/Ottawa, and contain direct **microphone/audio** measurements and verified defect labels. Record license, DOI/URL, download hashes, sample-rate/channel, device/acquisition method, speed/load and specimen identity where provided.
- Minimum meaningful evaluation: at least **3 independent original recording sessions per class** with test-recording predictions, and documented source grouping. Otherwise label the result **tiny feasibility/sanity pilot**, not performance validation. Avoid splitting segments of one recording across train and test. Do not claim unseen-specimen validation without specimen IDs.
- Any target previously consulted in an earlier phase (including Fei Xin/Figshare 21130786) is **not untouched**; document such prior contact.

## Frozen candidate / comparator and evaluation
1. Same pre-existing VII-S source feature extractor SHA-256 `d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a`: precisely first 2 seconds, mono microphone, 16,000 Hz resampling; normalized Welch FFT 28 log-frequency bins and envelope power 18 log-frequency bins.
2. **Comparator** `frozen_hybrid` = concatenated FFT and envelope features (46 dimensions).
3. **Candidate** `envelope_shape` = 18 envelope log-power bands minus their **per-record** mean, divided by per-record standard deviation plus `1e-6`, as evaluated in VII-T. Candidate is chosen from existing development results before reading the third target; its prior source-only selection did not reliably establish superiority.
4. Single fixed classifier for both: `make_pipeline(StandardScaler(), SVC(C=2, gamma='scale', class_weight='balanced'))`, sklearn labels as strings. No hyperparameter changes, class weights inferred from source data only. Train on the union of all 24 FSTF + 45 Ottawa **source** recordings; target source never used for fitting, transforms, normalization statistics, thresholds, candidate choice, or model selection.
5. Primary metrics per original recording: four-class macro-F1, balanced accuracy, raw accuracy, full confusion matrix, healthy false-positive fraction, total raw files correctly recognized, prediction for **each** held-out recording. Also report per-class recall and uncertainty with specimen-group resampling **only when independent specimen IDs support it**. Report target distribution shift, differences in class prevalence, sample quality, operating load and speed.
6. No performance target used to adapt model. Do not switch candidate or change class mappings after seeing outputs. All failed or incomplete third-dataset access attempts must be logged. A target with fewer than 3 original recordings/class may be used only for a transparently labeled sanity pilot, **not** an independent validation claim. Do not call retrospective dataset comparison a new untouched holdout.
7. The third source is a **single-use test**; after inspection it becomes development data, and any later modifications require another untouched source. No production integration or main/Vercel changes.

## Anticipated blockers
Official dataset archives may be unavailable or licenses may be restricted. Stop with verified catalog/protocol if raw microphone recordings cannot be downloaded; never fabricate a benchmark or substitute vibration sensor channels for audio.
