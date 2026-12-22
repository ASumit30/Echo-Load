# Echo-Load VII-Y | Unified acoustic dataset registry

22 December 2026 · Research branch · [Findings](REPORT.md) · [Registry](snapshot/registry.csv) · [Summary](snapshot/summary.json)

One row represents one original file. Use the table for provenance and splits. Never feed filenames, dataset keys, paths, hashes, group IDs, label metadata or split assignments to a diagnostic model.

## Verify offline

Use the whole research branch. Relative paths assume the current directory is `research/phases/vii-y`. Tested on Linux with CPython 3.12.16. The scripts reuse the dependencies of VII-X.

```bash
python -m pip install -r requirements.txt
python registry.py
python -m unittest -v
```

The verifier checks [published digests](snapshot/SHA256SUMS), group separation, coverage, eligibility and the metadata reserve without fetching signals. The tests also compare the original VII-X normal sample with the new reader. These checks cannot verify raw provider bytes in the absence of the originals.

## Rebuild from originals

Choose a private cache outside the repository with approximately 16 GiB free. Put the pre-existing private `Echo-Load-Phase-3-WAV-Corpus.zip` in that directory. The measured ZIP digest was `a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41`. The rebuild uses the embedded metadata and per-file hashes. The VII-K inventory comes from the [archived audit](../../archives/Echo-Load-Phase-VII-K.zip). Keep all third-party audio private.

```bash
set -e
cache="$HOME/echo-load-private/vii-y"
mkdir -p "$cache"
# Stage the Phase 3 archive before continuing.
python stage.py "$cache"
python acquire.py "$cache" --jobs 3
python registry.py --cache "$cache" --out "$cache/rebuilt"
diff -qr snapshot "$cache/rebuilt"
```

- [stage.py](stage.py) uses the previous phase's original verification functions for FSTF, Ottawa and AHU. [mafa.py](mafa.py) checks the union of the VII-U and VII-X manifests against public ZIP members. For the motor reserve it fetches only the IM-VACD metadata JSON.
- [acquire.py](acquire.py) reads the five official MCAD v1 catalogues, selects segment 1 per run and retrieves those ZIP members using byte ranges. A provider HTTP 503 interrupted one member. A resumed run verified the existing files and retrieved the missing member. Temporary downloads are promoted only after verification. [decode.py](decode.py) checks the BKC directory and XML, channel IDs, units, layout, finite values and nonconstant waveforms. It supports this specific layout.
- [sources.py](sources.py) reads the originals. [registry.py](registry.py) creates a deterministic snapshot. The published run reused the private Phase 3 archive and prior VII-X cache, acquired missing MAFAULDA rows and new MCAD data, and tested staging on a populated cache. A completely empty-cache end-to-end download was not tested. An upstream version change or different bytes require investigation.
- [channels.csv](snapshot/channels.csv) contains channel-level quality measurements and little-endian float32 signal hashes. RMS and peak use the stored unit. Mean step ratio compares block-boundary absolute differences to the mean absolute difference over the entire channel. This is a continuity diagnostic, not a calibration certificate. Exact floating-point text may vary on another numerical platform.

## Schema and usage

| Fields | Meaning |
|---|---|
| source, path, sha256 | Dataset, source-relative locator or unique basename within the source, and digest of the whole original file. A catalogue hash alone does not establish a local decode. |
| verification, hz, samples, microphone | Decoded or catalogue only. Sample count is per acoustic channel. MCAD channel 1 is volts and channels 2 and 3 are pascals. |
| lab, rig, machine, specimen, session | Namespaced group IDs where known. Rig IDs describe experiments. Session identifies linked views, chunks or an ESC source clip. Missing IDs are unknown and cannot establish independence. |
| rpm, load, load_unit | Dataset-specific metadata. FSTF and MAFAULDA use filename speed, Ottawa uses measured metadata, and AHU and MCAD use nominal settings. Added imbalance in grams differs from force or percentage of rated torque. Never substitute zero for missing values. |
| state, element, mechanism, position, detail | Health state, damaged element, mechanism, installed location and source-specific information. Blank means unknown or inapplicable. No provisional cage-to-inner mapping. |
| lineage | Source phase or catalogue ID used to build the row, including U+X and III+K intersections. |
| partition, target3 | Source-level role and inclusion label for the proposed three-class experiment. **Only nonempty target3 rows are eligible**. Filter on decoded status too. |

```python
from registry import HERE, load, verify
root = HERE / "snapshot"
verify(root)
rows = load(root / "registry.csv")
fit = [r for r in rows if r["partition"] == "fit"
       and r["verification"] == "decoded" and r["target3"]]
assert len(fit) == 58
```

The [separate reserve](snapshot/reserve.csv) contains public provider file and folder IDs, filenames, hashes and byte sizes. Do not fetch these signals during development.
