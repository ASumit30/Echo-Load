# Echo-Load Phase VIII-L

[Report](REPORT.md) · [Initial protocol](PREREGISTRATION.md) · [Post-hoc offset plan](POSTHOC_PLAN.md) · [Primary results](results.json) · [Centered-input results](centered_results.json) · [Tests](test-results.txt)

Exploratory anomaly scoring on the previously studied Ottawa UORED-VAFCLS v5 dataset. This is a physical-bearing-grouped experiment within one rig, not a blind final validation or a component-localization system. The source-fitted frozen specialist, candidate calibrations, FFT kNN and autoencoder are replayed from the existing checksum-locked audit. Twenty healthy recordings plus forty fault-stage recordings are evaluated at two fixed V-to-PCM gains.

## Reproduce

Use Python 3.12.16 and the existing exact dependency lock. The **60 original MAT records total approximately 303 MB** and are selectively fetched from the publisher's large ZIP. The original WAV corpus from the earlier audit is also required separately. It is not redistributed here; SHA-256 `a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41`.

```bash
python -m pip install -r research/phases/viii-online/requirements.txt
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
unset FULL
python research/phases/viii-l/acquire.py --out private-viiil/ottawa
python -m unittest discover -s research/phases/viii-l -v
python research/phases/viii-l/experiment.py \
  --target private-viiil/ottawa \
  --corpus /path/to/Echo-Load-Phase-3-WAV-Corpus.zip \
  --out /tmp/echo-viii-l.json
cmp research/phases/viii-l/results.json /tmp/echo-viii-l.json
python research/phases/viii-l/experiment.py \
  --target private-viiil/ottawa \
  --corpus /path/to/Echo-Load-Phase-3-WAV-Corpus.zip \
  --center --out /tmp/echo-viii-l-centered.json
cmp research/phases/viii-l/centered_results.json /tmp/echo-viii-l-centered.json
python research/phases/viii-l/simulation.py
```

The acquisition tool checks every selected file against both the v5 publisher metadata and the earlier immutable VII-Y registry. Previously downloaded matching files are reused; a changed or ambiguous file stops the run. Keep all target and source raw files outside version control. The predicted scores and alarm arrays align with the ordered `records` list in each result JSON; the JSON also records original hashes, fault stages, grouped calibration thresholds and clipping counts. Same-environment replays matched both experiment outputs byte for byte. CPU, package or provider changes can affect future reproductions.

Dataset: Mert Sehri and Patrick Dumond, *University of Ottawa Rolling-element Dataset – Vibration and Acoustic Faults under Constant Load and Speed conditions*, [version 5](https://doi.org/10.17632/y2px5tg92h.5), CC BY 4.0. The authors' [dataset article](https://pmc.ncbi.nlm.nih.gov/articles/PMC10331275/) describes the bearing states, units and experimental apparatus. The acoustic signals were windowed, scaled, resampled and scored in this work; no author endorsement is implied. The earlier DCASE corpus has separate noncommercial/share-alike conditions: consult the original source before reuse.
