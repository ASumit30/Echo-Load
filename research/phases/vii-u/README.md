# Echo-Load Research — Phase VII-U

**Preregistered third-laboratory acoustic bearing-fault evaluation; research only.**

**Source:** Federal University of Rio de Janeiro's [MAFAULDA](https://www02.smt.ufrj.br/~offshore/mfs/page_01.html) database. Official normal and underhang ZIPs; CSV microphone channel 8 (zero-based 7). The source does not state an explicit data redistribution license; the source files are *not* included.

**Prior preregistrations on GitHub (made before any MAFAULDA waveform was inspected):**
- `research/phases/vii-u/PREREGISTRATION.md`, GitHub commit `192f7a05df5cdf73ba460a9c2cefb0565f885a3f`.
- `research/phases/vii-u/TARGET_SELECTION.md`, GitHub commit `6b1f99be644a3fba4fa454477d08fb4399c50eb1`.

## Results: prospective, untuned target test

**Training:** 69 original microphone recordings from FSTF v1 (24) and Ottawa UORED-VAFCLS v5 (45). Both sources are checksum verified; all model training and preprocessing are fixed before reading target signals.

**Target:** 32 real microphone CSVs from a third rig (MAFAULDA), first 2 seconds per original recording, 50,000 Hz resampled to 16,000 Hz. Eight different speed-bin recordings per label at nominal 900, 1200, 1500, 1800, 2100, 2400, 2700, 3000 RPM; no augmented target samples.

| Frozen model | Correct | Accuracy | Macro-F1 | Healthy false alarms |
|---|---:|---:|---:|---:|
| Frozen VII-S FFT+envelope hybrid | 7/32 | 0.21875 | ~0.1740 | 4/8 |
| VII-T envelope-shape candidate | 7/32 | 0.21875 | ~0.1239 | 2/8 |

**Decision: no validated cross-machine improvement; neither model may be deployed.** Both correctly predict only 6/24 recordings from the three unambiguous target folders. The envelope model predicts no outer-race or rolling-element faults at all.

**Major ground-truth caveat:** MAFAULDA's original archive calls the putative inner-race folder `cage_fault`, whereas its detailed documentation describes an inner-race defect. A separate technical audit argues for mapping that folder to inner race, but this is not confirmed by independent physical specimen inspection. The four-class figures are provisional. The 24-recording healthy/outer/ball control excludes this disputed folder but is also poor.

**Physical independence caveat:** each fault type was recorded across different speeds, likely using the same defective specimen. Lab/acquisition independence is supported, but unseen-specimen independence is **not** established.

## Reproduce

From the repository root:

```bash
python -m pip install -r research/phases/vii-u/requirements.txt
python -m unittest discover -s research/phases/vii-u -p 'test_vii_u.py' -v
python research/phases/vii-u/run_vii_u.py --out research/phases/vii-u/observed_full_replay.json
```

The executable runner automatically downloads official archives, verifies the pinned FSTF whole-archive SHA-256 and each Ottawa MATLAB file's official SHA-256, and computes a SHA-256 for every selected MAFAULDA CSV. It aborts on missing or invalid recordings, never substitutes classes, uses only microphone data, and saves a prediction for every original target file. Total source archives are multi-GB but accessed using byte ranges; ~32 files are selected from MAFAULDA without copying the entire 13 GB collection.

For a standalone ZIP, the `frozen_vii_s/run_cross_lab.py` comparator is bundled. The research branch contains the same frozen source under `../vii-s/`, protected by the hash check.

The training source modules have had intermittent official-host 502 failures in earlier phases. If a dataset gateway fails or sends JSON in place of ZIP data, the script must stop rather than silently accept or replace source bytes. The local offline tests exercise contract and signal-processing boundaries, **not a full independent end-to-end replay of downloaded raw data**.

## Files
- `run_vii_u.py`: end-to-end frozen-source/target benchmark with checksums.
- `test_vii_u.py`: eight network-free regression tests.
- `REPORT.md`: experimental protocol, source limitations and results.
- `results_measured.json`: original evaluation predictions/metrics (GitHub copy includes full per-file evidence).
- `frozen_vii_s/`: byte-for-byte pinned VII-S code for standalone reproduction.
- `requirements.txt`, `SHA256SUMS`: dependencies and local research-package integrity.

All research remains on branch `research/phase-vii`; **no main, production site or Vercel change**.

### Replay verification

The committed functions reproduced all 64 predictions and original source feature hashes on SHA-verified recordings. The separate *fresh-download* end-to-end rerun is **blocked by upstream FSTF HTTP 502**; this is not a model computation error. See [REPLAY_STATUS.md](REPLAY_STATUS.md) for exact scope. The local archive includes all source code and its offline test suite; the original full prediction JSON remains linked in the GitHub research directory.
