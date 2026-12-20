# Echo-Load — Phase VII-W/Online acquisition preregistration

**Date:** 21 December 2026 IST. **Status:** frozen BEFORE opening or analyzing any AHU raw waveform. Research branch only.
**Source:** https://github.com/Lab-of-AMFD/AHU-Parabolic-Acoustic-Mirror-Bearing-Dataset
**Raw repository:** https://drive.google.com/drive/folders/1Ul3F-i-szqncYjdr7SBZS-g7-fdw6eT0
**Source author claims:** nine distinct defective bearing conditions (three locations × three damage mechanisms), plus healthy. Direct-microphone (DM) and parabolic-mirror (PM) acquisitions at 600/900/1200 RPM, nominal 5 kN, MATLAB `.mat` format, 20 kHz, 25 s each.
**File inventory before content inspection:** 30 DM recordings (27 defective and 3 healthy); 30 PM matched recordings; 9 lab images; 2 other items. Access-listing succeeded via public Google Drive. This was filename-only inspection; no acoustic samples read yet.
**License:** provider describes dataset as *open-access* but GitHub repository contains no explicit LICENSE file. Do not redistribute raw third-party bytes unless the owner or a governing license explicitly permits it.

## Test A: Preselected new-laboratory external holdout (PRIMARY)
Train the two **already frozen** source models from VII-U: 69 original source recordings (24 FSTF + 45 Ottawa); exact frozen VII-S feature extractor SHA-256 `d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a`.
- Model A: 46-d FFT + Hilbert-envelope log power bands, `StandardScaler()` then `SVC(C=2,gamma="scale",class_weight="balanced")`.
- Model B: 18-d per-record envelope shape `(e-e.mean())/(e.std()+1e-6)`, same classifier.
- Model/feature choices, source splits, class names and target evaluation fixed before target access.
- New lab target: all **30 AHU direct-microphone** recordings, 4 labels `healthy`, `inner`, `outer`, `ball`, mapped from AHU official folder names; report 4-class macro-F1, balanced accuracy, 4×4 confusion, per-class recall, healthy false alarms, every individual recording prediction. **Do not retrain on AHU or tune from held-out labels.**
- Simultaneously report independent 30-file **PM** microphone condition as a second acquisition method, *not independent physical specimens*. This allows source-to-mirror/DM comparison but is not an external second laboratory.
- Sample first 2 seconds, resample from original 20,000 Hz to 16,000 Hz via `resample_poly(x,4,5)`, channel selection determined from real MAT header and recorded in manifest. Same exact spectrum and envelope feature definitions.
- If any source file unavailable, report incomplete acquisition. Never silently substitute and never treat many excerpts of the same original file as independent measurements.

## Test B: New-source specimen-grouped feasibility (SECONDARY, exploratory)
Exclusively the 27 AHU DM fault recordings (exclude healthy). Three classes `inner`, `outer`, `ball`. Each `{location,mechanism}` pairing `{pitting,crack,wear}` is a physical bearing grouping; three speeds 600/900/1200 per group.
- Fixed `StandardScaler + SVC(C=2,gamma="scale",class_weight="balanced")` on 46-d hybrid and on envelope-shape vectors separately.
- Leave-one-physical-specimen-group-out across **9** groups; no recordings of held specimen in its train fold.
- Report class macro-F1, accuracy, per-record predictions and group confusion. A mere 3 specimens per location and mechanism shift make this feasibility, not deployment/generalization.
- PM cross-acquisition transfer may be analyzed separately with **explicit same-specimen leakage warning**; avoid treating paired methods as independent validation.

## Ethics, science and claims
- Download only public source files. Compute SHA-256 of original MAT, preserve original identifier, filename and URL, parse timestamps/sample/channel metadata, reject malformed waveforms.
- No redistribution without verified license. Preserve metadata, hashes, scripts and aggregate/recording-level predictions in public research branch.
- No changes to `main`, production website or Vercel. Any results are exploratory; no guarantee the measured fault-location diagnosis generalizes to unseen machine types.
- Defer MCAD (GUET 2026) until `.bkc` parser verified from actual samples; keep five Mendeley DOIs with file sizes and headers in the dataset registry.
