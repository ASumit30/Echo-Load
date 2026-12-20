# Phase VII-U — Reproducibility and independent-run status

**Date:** 21 December 2026. **Data preserved:** original verified target/source recordings in the isolated research session; original data **not redistributed**.

## Verified

- The pre-registered, source-only classifiers were fitted to FSTF (24 original files) + Ottawa (45 original files). All source archives/file SHA-256 integrity checks passed.
- All 32 third-source MAFAULDA original CSV files were accessed through official ZIP byte-range reads. Each file was checked for 250,000 rows, parsed using only microphone column 8, and SHA-256 recorded. Speed-bin selection matched the preregistration exactly.
- 8/8 packaged offline regression tests passed using local Python, NumPy, SciPy and scikit-learn.
- The exact GitHub-committed `run_vii_u.py` was retrieved via GitHub raw HTTP and imported in the isolated research Python session, alongside the SHA-locked VII-S acoustic extractor.
- Its deterministic target-file selection matched **all 32** target filenames; its independently re-fitted source-only training feature matrices matched the pinned hashes, and its evaluation reproduced **all 64 original per-record predictions**, both 4×4 confusion matrices and the two 7/32 headline results exactly.

## End-to-end rerun status

**Not completed.** A separate fresh Python subprocess executing the committed script with new official downloads stopped **before classifier training** because the FSTF Mendeley archive endpoint returned HTTP 502. A controlled retry using four requests returned HTTP 200 but the body was JSON containing the provider's gateway error, **not** the original ZIP, so the correct SHA-256 integrity gate refused those bytes.

**Do not claim independent end-to-end archive replay passed.** The original research execution and function-level replay on already SHA-verified recordings passed, but the separate fresh-source attempt was provider-blocked. Reattempt only when the upstream archive is accessible; retain pinned checksums.

## Remaining validation risks

- `underhang/cage_fault` is provisionally mapped to inner race; the dataset's filenames and prose conflict.
- Distinct recordings at different speeds can reuse the same damaged bearing. No unseen-specimen conclusion is justified.
- The source dataset was untouched for model selection before this phase but is now part of the development evidence; subsequent tuning requires another independent holdout.
- No pre-registered source-trained classifier demonstrated reliable cross-lab part-level fault identification. Do not deploy.
