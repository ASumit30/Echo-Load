# Echo-Load — Phase VII-T Scientific Audit

Date: 20 December 2026. Version: research, isolated and non-production.

## Motivation

Phase VII-S demonstrated severe acoustic domain shift between FSTF and Ottawa. With SVC on the frozen FFT+envelope hybrid, the model correctly diagnosed 10/45 Ottawa recordings when trained on FSTF and 5/24 FSTF recordings when trained on Ottawa. This is a collapse toward single-class predictions. Phase VII-T evaluates whether **source-only** per-record spectral normalization improves laboratory transfer without fitting to unseen target recordings.

## Data and protocol

- FSTF v1 (DOI 10.17632/n9y9c7xrz3.1): 24 real microphone recordings covering 4 shared fault/health labels across two microphone configurations and three speed settings; original ZIP SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d`.
- Ottawa UORED-VAFCLS v5 (DOI 10.17632/y2px5tg92h.5): 45 raw recordings for 15 independent bearings from the 20-specimen dataset, using microphone channel 1 (zero-based); the official archive's per-file SHA-256 checks must pass.
- Original files have 44,100 Hz and 42,000 Hz sampling rates, respectively. The frozen Phase VII-S `feature_extract` is used unchanged: exactly 2 seconds, resampled to 16,000 Hz; RMS-normalized Welch log-spectrum (28 bands), envelope spectrum (18 bands).
- Classifier: exactly `StandardScaler` + `SVC(C=2, gamma='scale', class_weight='balanced')` for every representation. Training is one laboratory, testing the other. Neither target labels nor target-domain samples are used for fitting/normalization.
- 11 **predeclared candidates**: frozen hybrid, per-record band means, band z-scores, robust centering, first differences, Gaussian high-pass at two scales, within-band rank, DCT skipping 3 low-order coefficients, FFT shape alone, envelope shape alone.
- Three-class *load confound control* excludes the ball-fault class from both datasets. This removes the known cross-label load mismatch in Ottawa but does not make the remaining lab conditions identical.

## External-laboratory four-class experiments

| Training → testing | Frozen hybrid | High-pass spectral contrast | Per-record envelope z-shape |
|---|---:|---:|---:|
| FSTF → Ottawa | 10/45 (22.2%) | 21/45 (46.7%) | **25/45 (55.6%)** |
| Ottawa → FSTF | 5/24 (20.8%) | 6/24 (25.0%) | **8/24 (33.3%)** |

Normalized envelope features: FSTF → Ottawa macro-F1 approximately **0.530**, with healthy false alarms **5/15**; Ottawa → FSTF macro-F1 approximately **0.260**, with healthy false alarms **4/6**. No four-class candidate produced a reliable cross-lab healthy/fault decision.

The envelope candidate was identified **after comparing multiple candidates on these datasets**, so these figures are development/selection results, not an untouched independent test.

## Load-control (healthy/inner/outer only)

- FSTF → Ottawa: frozen **10/35**, envelope normalized **23/35** (macro-F1 approximately **0.655**).
- Ottawa → FSTF: frozen **4/18**, envelope normalized **7/18** (macro-F1 approximately **0.310**).

## Source-only validation and model selection

This is the stricter generalization check: choose a candidate based only on within-source group-disjoint folds (leave one FSTF speed or one Ottawa bearing out), then evaluate that candidate on the separate laboratory.

| Source CV / external target | Source-chosen representation | Source CV macro-F1 | External correct |
|---|---|---:|---:|
| FSTF 4 classes → Ottawa | FFT band z-shape | 0.6643 | **10/45** |
| Ottawa 4 classes → FSTF | Hybrid band z-shape | 0.8366 | **6/24** |
| FSTF 3 classes → Ottawa | FFT band z-shape | 0.7714 | **10/35** |
| Ottawa 3 classes → FSTF | Envelope band z-shape | 0.9384 | **7/18** |

The envelope candidate worsened FSTF four-class leave-one-speed-out prediction from **14/24** (frozen) to **6/24** (normalized). This is a decisive warning against selecting by target-set performance.

## Source-only out-of-distribution gate

A 95th-percentile nearest-reference distance cutoff was derived using **only** source-laboratory leave-one-speed or leave-one-bearing examples. This is a heuristic, not a coverage guarantee.

| Source → target | Feature | Target accepted | Accepted correct | Healthy false alarms among accepted |
|---|---|---:|---:|---:|
| FSTF → Ottawa | Frozen hybrid | 0/45 | 0 | 0 (none accepted) |
| FSTF → Ottawa | Envelope z-shape | 23/45 | 10/23 | 2/8 |
| Ottawa → FSTF | Frozen hybrid | 0/24 | 0 | 0 (none accepted) |
| Ottawa → FSTF | Envelope z-shape | 22/24 | 8/22 | 4/6 |

The normalized representation increases coverage at the expense of many inaccurate accepted diagnoses. **No reliable uncertainty/abstention system was established.**

## Scientific decision

Retain **all** representations as exploratory, **promote none** into the product. The most important result is that source-only cross-validation does not reliably select a transferable representation. Further tuning on FSTF/Ottawa risks test-set overfitting.

Next research priority: obtain a **third, untouched and independently recorded** component-labeled acoustic corpus; pre-register one candidate, source-only training/calibration and metrics *before* opening target labels. Compare with frozen VII-S, report group-level uncertainty and failures, and only then consider product integration.

## Reproducibility status

Executed original frozen Phase VII-S code with its pinned SHA-256 and verified source files; frozen cross-lab results reproduced. All candidate scores above are measured in the isolated research runtime; independent end-to-end replay is **blocked by upstream Mendeley API 502 responses**, including a misleading HTTP 200 JSON `code: 502` body that the frozen FSTF SHA-256 check correctly rejects. See `REPLAY_STATUS.md`. See `README.md`, `run_vii_t.py`, `test_vii_t.py`, `results_measured.json` and `SHA256SUMS`.

**Production main, application and Vercel were not touched.**