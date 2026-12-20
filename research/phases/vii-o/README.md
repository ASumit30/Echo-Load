# Echo-Load Phase VII-O: RPM-uncertainty and fault fingerprint benchmark

This research package includes the unmodified original Phase VII-N generator, a frozen-baseline rerun, two candidate representations and an independent missing-shaft-fundamental stress test.

**Measured synthetic noisy macro-F1:** frozen hybrid 46.59%; uncertainty-bank hybrid 52.18%; acoustically refined hybrid 58.34%. **After eliminating the 1× shaft-frequency tone in the held-out signal:** 45.31%, 53.47%, 41.84%, respectively. No real-machine diagnostic claims.

See [REPORT.md](REPORT.md) for protocol, limitations and interpretation.

## Run

```bash
python -m pip install -r requirements.txt
python -m unittest discover -v -p 'test_vii_o.py'
cd phase_vii_n_original
python -m unittest -v test_fingerprints
cd ..
python vii_o_benchmark.py
```

`vii_o_benchmark.py` writes `results.json`, `predictions.csv`, and `rpm_predictions.csv` to the current package root. Keep the original input package and the original generator intact when making new experiments.

## Files

- `vii_o_benchmark.py`: reproducible VII-O candidate experiment and held-out negative control.
- `test_vii_o.py`: six regression tests for interval bounds, waveform notch, silent input and frequency-fingerprint behavior.
- `results.json`: per-seed class confusion matrices, summaries and ablation results.
- `predictions.csv`: 5,400 individual held-out predictions across ten methods.
- `rpm_predictions.csv`: 540 prior/refined RPM estimates and errors.
- `phase_vii_n_original/`: frozen predecessor source and original artifacts.
- `baseline_rerun_stdout.txt`: fresh rerun of the original predecessor benchmark.
- `benchmark_stdout.txt`: fresh VII-O benchmark summary.
- `REPORT.md`: methods, results and limitations.
- `SHA256SUMS.txt`: archive artifact checksums.

Dependencies were recorded from the execution environment. This research package does not alter the deployed Echo-Load application.
