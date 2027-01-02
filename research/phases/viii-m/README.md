# Echo-Load Phase VIII-M

[Results report](REPORT.md) · [Frozen protocol](PREREGISTRATION.md) · [Selected original WAVs](selection.csv) · [Scores and predictions](results.json) · [Per-condition results](condition_summary.csv) · [Regression log](test-results.txt)

Research-only evaluation of two prior source-trained models and normal-only machine-local baselines on four devices from MFAD v1. Test files come from different recording conditions than normal training files, but some test dates differ by weeks and fit/reference/calibration takes share a continuous condition. This is one laboratory, four individual devices, and deliberately changed operating states: it is not a validation of arbitrary bearing-fault diagnosis.

## Reproduce

Python 3.12.16 and the existing pinned dependencies were used. The download tool selects about **776 MB** from three large official Zenodo ZIP files using byte ranges and verifies the SHA-256 of all 120 original WAVs against the selection. It reuses verified local files. The original Phase 3 DCASE WAV corpus is separately required; its SHA-256 is `a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41`. Keep both data sources outside version control.

```bash
python -m pip install -r research/phases/viii-online/requirements.txt
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
unset FULL
python research/phases/viii-m/acquire.py --out private-viiim/audio
python -m unittest discover -s research/phases/viii-m -v
python research/phases/viii-m/experiment.py \
  --target private-viiim/audio \
  --corpus /path/to/Echo-Load-Phase-3-WAV-Corpus.zip \
  --out /tmp/echo-viii-m.json
cmp research/phases/viii-m/results.json /tmp/echo-viii-m.json
python research/phases/viii-m/summarize_results.py --out /tmp/echo-viii-m-conditions.csv
cmp research/phases/viii-m/condition_summary.csv /tmp/echo-viii-m-conditions.csv
python research/phases/viii-m/simulation.py
```

To reconstruct the selection from publisher metadata rather than trusting the checked-in lock:

```bash
mkdir -p private-viiim
curl -fL https://zenodo.org/api/records/25626424/files/metadata.csv/content -o private-viiim/metadata.csv
curl -fL https://zenodo.org/api/records/25626424/files/checksums_sha256.txt/content -o private-viiim/checksums_sha256.txt
python research/phases/viii-m/freeze_selection.py \
  --metadata private-viiim/metadata.csv \
  --checksums private-viiim/checksums_sha256.txt \
  --out /tmp/echo-viii-m-selection.csv
cmp research/phases/viii-m/selection.csv /tmp/echo-viii-m-selection.csv
```

The selection script checks the provider-published file checksums and validates roles, session identities and all individual selected SHA-256 hashes. The actual benchmark checks the earlier DCASE source replay and refuses a corrupted WAV. `results.json` records per-device condition dates, scores, flags, thresholds and resampling clipping counts. Full same-environment replay matched byte for byte; later package versions, hardware and dataset availability may affect reproduction.

Source data: Takao Tomono, Kazuya Tsujimura and Hidenori Tanaka, *MFAD: Model-Factory Acoustic anomaly Dataset (v1)*, [doi:10.5281/zenodo.25626424](https://doi.org/10.5281/zenodo.25626424), [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). Audio was windowed and resampled for this experiment. The companion paper is [arXiv:2612.49166](https://arxiv.org/abs/2612.49166). The separate DCASE source corpus has its own noncommercial/share-alike terms; check its provider before reuse.
