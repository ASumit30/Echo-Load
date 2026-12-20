# Echo-Load — Phase VII-Q Research Package

**A real-acoustic, specimen-independent bearing fault classification benchmark**, not a production diagnostic engine.

## Research outcome

The University of Ottawa UORED-VAFCLS **version 5** has 20 physical bearing specimens, each with healthy, developing and faulty recordings. We retrieved and SHA-256-verified all 60 original MATLAB files. The 10-second, 20-fold leave-one-bearing-out hybrid achieved **47/60 = 78.33% accuracy and 0.7664 macro-F1**, versus 44/60 for the FFT baseline. The RPM-bank hybrid produced **identical** scores and predictions to the fixed-order hybrid. These results are exploratory and subject to class/operating-condition confounds, particularly ball faults recorded under a different load.

See `REPORT.md` for the full methodology, confusion matrix, per-class failures and caveats. `observed_summary.json` is a compact capture of the measured results.

## Contents

- `run_ottawa.py` — networked official dataset loader, per-file SHA verification, audio-only features, physical-bearing grouped folds, and result export.
- `test_protocol.py` — 8 offline regression/protocol tests. Synthetic test fixtures are **not** claimed as fault-classification validation.
- `requirements.txt` — Python dependencies.
- `requirements.measured.txt` — observed model runtime versions used for the published results (plus network support packages).
- `REPORT.md` — scientific results and limitations.
- `observed_summary.json` — observed aggregate results, not fabricated samples.
- `observed_summary.csv` — compact tabular comparisons.

## Reproduction

Python 3.11 recommended, from this directory:

```bash
python -m pip install -r requirements.measured.txt
python -m unittest -v test_protocol.py
python run_ottawa.py --output out
```

The runner queries `https://data.mendeley.com/public-api/datasets/y2px5tg92h` and uses HTTP range requests against the official version-5 ZIP to download **only 60 source MATLAB entries**, checking SHA-256 of every entry. A network connection with access to Mendeley/S3 is required. You can alternatively supply the official complete version-5 archive with `--archive /path/to/file.zip`; the file is several gigabytes, but entries are read selectively from disk. **No source recordings are included here.**

The generated `out/` folder contains per-record predictions, source SHA manifest, protocol configuration and metrics for both 2-second and 10-second windowing, an experiment excluding the load-confounded ball-bearing specimens, and an exploratory unknown-fault-family rejection stress test.

## Scientific boundaries

- LOBO means **independent physical bearings on the same rig**, not independent motors, sound environments or factories.
- `cepstral` refers to DCT(log-frequency-band energies) and is not canonical MFCC.
- `hybrid` is an FFT+envelope+nominal-order **SVM research baseline**, **not** the frozen ELAAF v2.1 algorithm.
- No electrical load, calibrated root-cause confidence or compound-fault decomposition was validated. An **exploratory** unknown-fault rejection test was conducted and failed (hybrid 6/40 unknown fault samples detected, 4/20 withheld healthy samples rejected); it is not a calibrated open-set system.
- Operating conditions and physical bearing designs still influence the audio. Do not represent these numbers as independent industrial diagnostic accuracy.
- No production website, main GitHub branch or Vercel deployment changes were made.
