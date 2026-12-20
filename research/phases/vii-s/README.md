# Phase VII-S — Cross-Laboratory Fault Diagnosis

An **external validation stress test** of Echo-Load's acoustic fingerprinting research. **Result: generalization failure, not a new production model.**

## Reproduce

```bash
python -m pip install -r requirements.txt
python -m unittest -v test_cross_lab.py
python run_cross_lab.py --out results_cross_lab.json
```

The script retrieves two CC BY 4.0 original datasets, verifies the official source hashes, uses the same 2-second, 16 kHz preprocessing and evaluates four shared classes in both cross-laboratory directions. It also includes independent sensor, 1,800 RPM and three-class (load control) comparisons. All test recordings remain outside the training dataset. **No source recording or derived window appears in both source training and target testing.**

The Ottawa ~3.2 GB combined archive is indexed via HTTP byte ranges; only relevant original MATLAB members are fetched. Original data redistribution is excluded. The **exact GitHub runner** was subsequently executed end-to-end against both sources and reproduced all 60 model×protocol comparisons and six OOD results; see `RERUN_VALIDATION.md`.

### Results

- FSTF→Ottawa, 4 classes: **10/45 (22.22%)**, macro-F1 **0.0909** for hybrid.
- Ottawa→FSTF, 4 classes: **5/24 (20.83%)**, macro-F1 **0.1591** for hybrid.
- FSTF→Ottawa, matched-load 3 classes: **10/35 (28.57%)**.
- Training-only out-of-distribution hybrid distance filter: **100% refusal** on both cross-dataset test directions, zero diagnostic coverage.

See `REPORT.md` for methodology, caveats and the research decision. `observed_summary.json` is an audit summary from the measured remote experimental session; the executable script generates full record-by-record predictions when run with data access. **The committed script was subsequently rerun end-to-end in an isolated research environment and matched the original results.**