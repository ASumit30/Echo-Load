# Echo-Load Phase VIII-J/K

[Measured report](REPORT.md) · [Preregistered protocol](PREREGISTRATION.md) · [Per-window predictions](results.json) · [Test output](test-results.txt)

Research-only replay of the frozen VII-K specialist scores and Phase VIII source folds on a KAIST bearing rig, with source-only, target-calibrated and local-normal operating conditions. All claims are bounded by the one-rig data and five held-out normal windows. Third-party audio and the historical DCASE WAV corpus are not committed to GitHub.

## Dependencies and data

From the repository root, create a Python 3.12.16 environment and use the existing exact package lock. The publisher's 47 MB `acoustic.zip` is selectively retrieved and verified, not the full 4.25 GB dataset. The original selected WAV corpus is separately required, SHA-256 `a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41`; obtain the earlier project copy and keep it outside Git.

```bash
python -m pip install -r research/phases/viii-online/requirements.txt
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
unset FULL
python research/phases/viii-jk/acquire.py --out private-jk/kaist-acoustic.zip
python -m unittest discover -s research/phases/viii-jk -v
python research/phases/viii-jk/experiment.py \
  --target private-jk/kaist-acoustic.zip \
  --corpus /path/to/Echo-Load-Phase-3-WAV-Corpus.zip \
  --out /tmp/echo-viii-jk-results.json
cmp research/phases/viii-jk/results.json /tmp/echo-viii-jk-results.json
```

The source fold uses the exact audit archive and calibration implementation already in the repository. Every selected original audio member is checked against the SHA-256 digest in `experiment.py`. The model fit and target scoring are independently rerun; the published prediction file contains scores and identifiers only, not audio. Replay matched byte for byte in the environment recorded in `results.json`; floating-point libraries, CPU and upstream availability can affect later reproductions. The acquisition script stops if the publisher changes the metadata, version, size or checksum.

The underlying target source is Jung et al., *Vibration, Acoustic, Temperature, and Motor Current Dataset of Rotating Machine Under Varying Load Conditions for Fault Diagnosis*, [version 6](https://doi.org/10.17632/ztmf3m7h5x.6); publisher metadata indicates [CC BY 4.0](https://creativecommons.org/licenses/by/4.0/). The original data were resampled, gain-scaled, split into windows and scored for this experiment; no endorsement by its creators is implied. The historical DCASE source corpus has its own noncommercial/share-alike terms; consult its original provider before reuse. The accompanying dataset paper is [doi:10.1016/j.dib.2023.109049](https://doi.org/10.1016/j.dib.2023.109049).
