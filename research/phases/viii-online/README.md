# Echo-Load VIII Online

[Report](REPORT.md) · [Study status](STATUS.md) · [Dataset assessment](DATASETS.md) · [Initial protocol](PREREGISTRATION.md) · [Rate amendment](AMENDMENT.md) · [Seven-condition extension](EXTENSION_PLAN.md) · [BLDC plan](BLDC_PLAN.md) · [Journal plan](JOURNAL_PLAN.md)

This is a research experiment, not a deployed fault detector. Predictions are published; third-party raw recordings are not. The DCASE source corpus has noncommercial, share-alike terms. Follow each provider's licence.

## Environment

Run from the repository root with Python 3.12.16. The original Phase VII-K archive is already in `research/archives` and its checksum is verified before the frozen feature extractor is loaded. The local Phase 3 WAV corpus is needed separately and was obtained in an earlier phase. It is not stored in this repository. Its SHA-256 is `a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41`.

```bash
python -m pip install -r research/phases/viii-online/requirements.txt
export OPENBLAS_NUM_THREADS=1
export OMP_NUM_THREADS=1
export MKL_NUM_THREADS=1
python -m unittest discover -s research/phases/viii-online -v
```

The twelve offline tests verify the locked file grid, labelled cohorts, original threshold preservation, simulation determinism, conformal edge cases, RPM calculations and saved predictions. Full audio verification requires the original files.

## Retrieve the public target recordings

Keep raw data outside GitHub. From the repository root:

```bash
mkdir -p private-viii
python research/phases/viii-online/acquire.py
python research/phases/viii-online/acquire_extension.py
python research/phases/viii-online/acquire_journal.py
curl -fLsS 'https://data.mendeley.com/public-api/datasets/j4yr5fmhv4' -o private-viii/bldc_metadata.json
curl -fLsS 'https://data.mendeley.com/public-api/zip/j4yr5fmhv4/download/1' -o private-viii/bldc.zip
```

IM-VACD acquisition uses the exact v2 archive paths and the existing VII-Y metadata reserve. Every downloaded file is checked by SHA-256 and against the selected ZIP member CRC. [target_lock.csv](target_lock.csv) records the identities of the original 32 files. It was generated from those already-selected results after the first evaluation, and is a replay lock. The selection criteria were committed before opening those target signals. The extension selects the 96 additional files specified in [EXTENSION_PLAN.md](EXTENSION_PLAN.md). [extension_lock.csv](extension_lock.csv) was generated after that evaluation as a replay lock. Full paths, IDs and digests are included in [extension results](extension_results.json).

The BLDC script verifies all 43 WAVs individually against the provider v1 metadata. The ZIP is a data container; its locally computed SHA is recorded in [BLDC results](bldc_results.json). The loader checks the class counts and file headers. The journal loader verifies the provider SHA-256 for its 6.84 GB archive and streams one TDMS member at a time to temporary disk. Allow roughly 8 GB free for that archive and one extracted member. The Mendeley download gateway sometimes fails. Abort on missing, ambiguous or changed data rather than relaxing the hashes.

## Reproduce and compare

Place `Echo-Load-Phase-3-WAV-Corpus.zip` in the repository root, then:

```bash
python research/phases/viii-online/benchmark.py --out /tmp/echo-viii-primary.json
cmp research/phases/viii-online/results.json /tmp/echo-viii-primary.json

python research/phases/viii-online/extension.py --out /tmp/echo-viii-extension.json
cmp research/phases/viii-online/extension_results.json /tmp/echo-viii-extension.json

python research/phases/viii-online/bldc.py --out /tmp/echo-viii-bldc.json
cmp research/phases/viii-online/bldc_results.json /tmp/echo-viii-bldc.json

python research/phases/viii-online/journal.py --out /tmp/echo-viii-journal.json
cmp research/phases/viii-online/journal_results.json /tmp/echo-viii-journal.json

cp research/phases/viii-online/simulation_results.json /tmp/echo-viii-simulation.json
python research/phases/viii-online/simulation.py
cmp research/phases/viii-online/simulation_results.json /tmp/echo-viii-simulation.json
```

The primary script first compares both source folds' frozen specialist raw scores, fused scores and alarm flags against the archived audit. It then reports both prespecified rate interpretations. The extension, BLDC and journal scripts verify that source thresholds and previous source predictions remain unchanged. A same-environment replay of all five outputs matched byte-for-byte. CPU, package versions and provider availability can affect future reproduction.

The 128 IM-VACD recordings, 43 BLDC recordings and ten journal TDMS originals are highly dependent within motors and acquisition conditions. Journal fault labels are provisional and its sensor gain was fixed after normal-file metadata were inspected. Any comparison is descriptive. The source normal and fault data may differ by machine identity. Never treat individual repeated clips as independent machines.
