# Echo-Load Phase VII-P — Real-acoustic exploratory benchmark

This package benchmarks **real recorded bearing sounds** under held-out RPM settings. It is exploratory research, not validated production fault diagnosis.

**Key finding:** A proposed hybrid/RPM-search-bank feature representation classified **14/18 direct-microphone FSTF recordings** at unseen speed settings, compared with **12/18** for a fixed-RPM hybrid. But **only 1/3 healthy** direct-mic samples was accepted and cross-microphone transfer failed badly. The shared physical bearing specimens prevent claims of across-machine generalization.

## Package contents

- `REPORT.md`: Detailed method, results, sources, limitations.
- `benchmark_fstf.py`: Complete self-contained feature extraction and leave-speed-out SVM benchmark. Generates per-record predictions and full confusion matrices.
- `test_benchmark_fstf.py`: Six verified regression tests.
- `results_measured.json`: Results measured on original real FSTF recordings in the Firecrawl research runtime (20 December 2026).
- `requirements.txt` and `versions_used.txt`: Dependencies and exact environment.

## Reproduce

Run on a machine with Internet access and Python 3.11+:

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_benchmark_fstf.py
python benchmark_fstf.py --download --output out
```

Or supply the manually downloaded original **FSTF version 1** dataset with `--archive PATH_TO_ZIP`. The script checks its SHA-256; the original ~75 MB archive is *not* included in this ZIP due to its size. Official source: https://data.mendeley.com/datasets/n9y9c7xrz3/1 (CC BY 4.0).

**Scientific integrity:** The classification code is a VII-O-*inspired* research adaptation and does NOT represent an exact frozen ELAAF v2.1 rerun. Dataset has fixed fault-specific bearings; speed-held-out folds alone cannot establish unseen-bearing performance or independent fault localization.

Research only: no deployed Echo-Load files modified.
