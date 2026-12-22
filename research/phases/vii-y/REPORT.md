# Phase VII-Y | What can actually be compared?

**Decision.** Use 127 original files for an exploratory three-class transfer experiment. No model was fitted or scored in this phase. The registry cannot establish reliable industrial performance, identification of an installed component or a gain over ELAAF.

## Inventory

| Source | Indexed | Decoded | Main constraint |
|---|---:|---:|---|
| [FSTF](https://doi.org/10.17632/n9y9c7xrz3.1) | 36 | 36 | Two acquisition methods. Physical bearing IDs unresolved. |
| [Ottawa UORED](https://doi.org/10.17632/y2px5tg92h.5) | 60 | 60 | 20 bearings with three stages per bearing. Load is associated with class. |
| [AHU](https://github.com/Lab-of-AMFD/AHU-Parabolic-Acoustic-Mirror-Bearing-Dataset) | 60 | 60 | Nine faulty specimens and one healthy reference group, with paired microphone views. |
| [MAFAULDA](https://www02.smt.ufrj.br/~offshore/mfs/page_01.html) | 48 | 48 | 32 VII-U files plus 32 VII-X files minus 16 exact overlaps. Eight disputed cage-folder labels are excluded from named-element use. |
| [MCAD](https://doi.org/10.1016/j.dib.2026.112919) | 225 | 45 | One common rig. Consecutive segments and three microphones share one run. |
| [DCASE 2020](https://zenodo.org/records/3678171) | 320 | 320 | 16 machine IDs across four families. Binary anomaly labels only. |
| [ESC-10](https://github.com/karolpiczak/ESC-50) | 100 | 100 | Background audio only. Preserve the source clip grouping. |
| **Total** | **849** | **669** | **180 catalogue-only files, all MCAD** |

The [registry](snapshot/registry.csv) has 849 distinct whole-file SHA-256 values. Different hashes do not prove distinct physical sources or rule out near duplicates. The DCASE and ESC files were checked against the private Phase 3 manifests. All 256 fan/pump hashes matched both VII-K window inventories. The DCASE mirror has not been authenticated against the primary archive. Keep its use within the applicable noncommercial licence. No raw files are in this commit.

## MCAD sampling and verification

Cuifeng Xu and colleagues' CC BY 4.0 v1 collections cover [normal](https://doi.org/10.17632/j99rf8rsrz.1), [inner pitting](https://doi.org/10.17632/w9d6g35kcy.1), [outer pitting](https://doi.org/10.17632/g2kzkwnkgw.1), [cage fracture](https://doi.org/10.17632/jvv7p4wfgv.1) and [compound pitting](https://doi.org/10.17632/bbvhrygxjz.1). Each has 800, 1000 and 1200 RPM at 0%, 15% and 30% rated torque. File paths use the catalogue spelling, including lowercase lc for cage.

- Verified the first ten minutes of all 45 runs against the provider hashes. This covers 10,617,540,945 original bytes and 7.5 hours of recording time, including the normal sample from VII-X. The other 180 segments have metadata only. Selecting the first segment systematically omits later-run behavior.
- All 135 channels decoded at 32,768 Hz with 19,660,800 finite, nonconstant samples each. All channel hashes were distinct and all three VII-X reference hashes matched. [Measurements](snapshot/channels.csv) include step ratios spanning 0.911 to 1.180. No vendor export comparison or independent sensor calibration was performed.
- Count a run once. Five files, three microphone views and any future windows remain in one group. Specific bearing reuse across conditions is unknown. Keep the whole source on the transfer side.

## Frozen file selection for the next exploratory study

| Role | Sources | Normal | Inner race | Outer race | Total |
|---|---|---:|---:|---:|---:|
| Fit | FSTF and Ottawa | 26 | 16 | 16 | 58 |
| Validation | AHU | 6 | 18 | 18 | 42 |
| Transfer | MCAD | 9 | 9 | 9 | 27 |

The three roles share no known lab, rig, machine, specimen, session or whole-file digest. Only rows with a nonempty target3 are eligible. Exclude all other rows from training, scaling, model selection and scoring in that task. AHU was previously studied. MCAD underwent labeled quality review. This is exploratory evaluation. In particular the six AHU healthy files represent one reference group.

**Confounding.** All ten Ottawa ball-fault files report 0 N, while the other 50 report 400 N. The [dataset article](https://pmc.ncbi.nlm.nih.gov/articles/PMC10331275/) identifies the third and fourth columns as speed and load. In all 60 MAT files these metadata values occupy the first row and the remaining entries in those columns are zero. The registry retains the recorded speeds of 1700–2190 RPM, including 2190 RPM in O_7_2.mat, without changing prior experiments. Removing ball faults prevents this particular shortcut. Speed, device and rig differences remain.

For VII-Z, freeze the feature definitions, thresholds, baseline models and channel aggregation rule before evaluating MCAD. Score one prediction per run, report results by load and speed, macro-F1, per-class recall and healthy false alarms. Compare acoustic-only and supplied-speed variants separately. Do not tune against transfer results. No model may consume class-bearing file paths or source labels.

## Blind validation remains open

The [metadata reserve](snapshot/reserve.csv) records all 256 provider entries from Mert Sehri's [IM-VACD v2](https://doi.org/10.17632/yc8yhg5xjd.2). Only 168 basenames are unique. Use provider IDs and folders. No signal bytes from this source were requested for VII-Y. The provider describes eight motors and three phones. Motor identity and fault type may be confounded, and the published faulty-bearing code does not distinguish inner and outer race. This is a candidate for a future motor-level screen. **Zero independent rigs are confirmed as eligible for a blind three-class bearing test.** That requires a separate source with trustworthy physical identities, compatible labels and multiple independent specimens per state.

[Reproduction and schema](README.md) · [Offline checks](test_registry.py) · [Snapshot digests](snapshot/SHA256SUMS)
