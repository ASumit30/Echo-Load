# Phase VII-U — deterministic target sampling and label provenance

**Committed before any MAFAULDA microphone CSV is opened or scored.** First preregistration: [PREREGISTRATION.md](PREREGISTRATION.md) (commit `192f7a05df5cdf73ba460a9c2cefb0565f885a3f`).

## Selected independent acquisition source
Official Federal University of Rio de Janeiro MAFAULDA dataset, https://www02.smt.ufrj.br/~offshore/mfs/page_01.html. Train exclusively on FSTF and Ottawa as frozen in the initial preregistration; this source is **third-laboratory TEST ONLY**. Original CSVs are publicly retrievable; source's explicit copyright/reuse license is not stated. Do not redistribute its raw recordings.

### Acquisition strata
- `normal/<speed_Hz>.csv` → healthy.
- `underhang/outer_race/0g/<speed_Hz>.csv` → outer race.
- `underhang/ball_fault/0g/<speed_Hz>.csv` → rolling element.
- `underhang/cage_fault/0g/<speed_Hz>.csv` → **PROVISIONAL** inner-race mapping only. There is a material contradiction: official prose describes inner-track faults, but the downloadable directory says `cage_fault`. The independent diagnostic audit https://github.com/tzarcrept/bearing-fault-detection#bearing-label-check-cage_fault--inner-race argues for inner-race based on hardware and fault-frequency inspection, but the mapping is not independently verified by specimen inspection. Any four-class classification result is provisional, not definitive clinical/industrial fault ground truth. Report the raw directory label alongside each prediction and analyze the three unambiguous classes separately, without changing the pretrained four-class model.

All bearing-fault strata use underhang positioning and `0g` added imbalance mass. Normal recordings have no induced fault. Other machine-loading or bearing-design differences remain possible.

### Pre-fixed selection: 8 original recording files per class
Use nearest-to-target **nominal RPM** filenames, for target speed bins `[900,1200,1500,1800,2100,2400,2700,3000]`, in this order. The nominal shaft frequency (Hz) is parsed from the CSV basename; `rpm = 60 * Hz`. For each class and bin, select a UNIQUE as-yet-unused file that minimizes absolute RPM difference. Tie break by lexicographically smallest full pathname; require absolute deviation <=150 RPM. If a class lacks a valid unique match, record the failure without substitution or adapting the speed bins. The resulting original recordings are the statistical units: exactly 8/class, 32 total expected. No pseudo-independent sliding windows or data augmentation.

CSV spec from official primary documentation: 250,000 samples at 50,000 Hz and 8 comma-separated channels; microphone is the **8th** channel (zero-based column index 7). Extract exactly first 100,000 source samples (2s) of microphone; resample using `scipy.signal.resample_poly(x,8,25)` to 16,000 Hz, then apply the **identical** normalized FFT and envelope feature definitions of VII-S. Do not use other channels (tachometer/vibration), nominal RPM, file path, sensor ID or fault label as features. Reject missing, nonfinite or malformed recordings; record SHA-256 for each original archive-extracted CSV. Do not adjust methodology based on test outcomes.

## Frozen baseline/candidate
Union of 24 FSTF microphone files and 45 Ottawa microphone files (four common states) as training data only. Same `StandardScaler()` + `SVC(C=2, gamma='scale', class_weight='balanced')`. Compare `frozen_hybrid` 46-d FFT+envelope vector against `envelope_shape` 18-d normalized envelope log-band vector `(e-e.mean())/(e.std()+1e-6)`. Fixed prior to this source. Report accuracy, macro F1, balanced accuracy, 4×4 confusion, per-fault recall and healthy false alarms, plus every prediction. Include raw-label ambiguity prominently.

## Claims
This third-lab test evaluates acquisition-domain shift, **NOT independence of physical defective specimens**, because the same defective bearing may be reused at different RPMs. Preregistration predates audio access, but the third source becomes development data after first evaluation. If labels cannot be verified beyond the directory conflict, the four-class score is **provisional** and not proof of accurate inner-race diagnosis. No production or main-branch changes.
