# Echo-Load Research — Phase VII-T

**Scope:** Source-only acoustic domain normalization, cross-laboratory transfer, and input-distribution rejection. **Research only.**

## Research question

Can fixed microphone-only spectral representations identify **healthy, inner-race, outer-race and rolling-element faults** after moving from FSTF (Sidi Mohamed Ben Abdellah University) to Ottawa (University of Ottawa), and vice versa, without fitting to target labels or target spectra?

## Scientific result

The best *post-hoc development candidate*, `envelope_shape`, raised FSTF → Ottawa four-class correct predictions from **10/45 to 25/45**, and Ottawa → FSTF from **5/24 to 8/24**. However, source-only selection using group-disjoint validation chose **other** representations for the four-class trials, achieving only **10/45 and 6/24** externally. The normalized-envelope representation degraded FSTF source-speed-holdout performance **14/24 → 6/24**. This is **not** a generalization breakthrough and **not** production quality.

Most source-only OOD cutoffs still reject too many recordings, and accepting more target recordings does not establish reliable fault diagnosis. Full per-record predictions and confusion matrices are committed separately as `results_measured.json` on the research branch. **Independent end-to-end runner replay is currently blocked by upstream dataset gateway errors; see `REPLAY_STATUS.md`.**

## Reproduction

From the repository root, install `research/phases/vii-t/requirements.txt` in a virtual environment, then run:

```bash
python -m unittest discover -s research/phases/vii-t -p 'test_vii_t.py' -v
python research/phases/vii-t/run_vii_t.py --out research/phases/vii-t/results_vii_t.json
```

The runner imports `../vii-s/run_cross_lab.py`, **checks its SHA-256**, verifies original raw dataset SHA-256 values, downloads each upstream dataset, uses a fixed 16 kHz / 2 s microphone-only feature extractor, performs 11 source-only normalization candidate comparisons, reports 5 external protocols and 4 source-only CV controls, and evaluates source-only out-of-distribution thresholds. No raw data or third-party spectrogram images are distributed.

For a standalone research package, `frozen_vii_s/run_cross_lab.py` is included as an exact-byte copy and accepted as a fallback.

## Sources and attribution

- FSTF, A. Ait Ben Ahmed, *Sound Datasets of a Rolling Element Bearing under Various Operating Conditions*. DOI https://doi.org/10.17632/n9y9c7xrz3.1, CC BY 4.0.
- UORED-VAFCLS, M. Sehri and P. Dumond, *University of Ottawa Rolling-element Dataset — Vibration and Acoustic Faults under Constant Load and Speed Conditions*. DOI https://doi.org/10.17632/y2px5tg92h.5, CC BY 4.0.

## Nonclaims and restrictions

- **Not** validated on an untouched independent dataset: these two datasets have already informed candidate selection.
- Distinguishes fault classes only within the tested bearing setup; not a complete motor/pump/fan component localization engine.
- Original Ottawa ball-fault samples are at a different recorded load. Three-class results exclude that class from both training and testing, but cannot eliminate other lab differences.
- Source-only calibration of rejection scores does **not** confer guaranteed coverage, safety or conformal validity.
- Do **not** merge a diagnostic model into `main`, deploy to Vercel, or make industrial performance claims on the basis of this study.

Read `REPORT.md` for measured results, failure cases and limitations.