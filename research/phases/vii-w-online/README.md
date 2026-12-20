# Echo-Load — Phase VII-W/Online

**Research-only online acquisition and bearing fault-location validation** — 21 December 2026.

This *parallel internet-first track* continues the Echo-Load research lab. It does **not** remove the physical laboratory access issue in [`VII-W`](../vii-w/README.md), but it avoids blocking acoustic research while a lab sponsor is unavailable. No production website, GitHub `main` or Vercel application changes.

## What was actually done

- Independently downloaded and verified **60/60 authentic AHU MATLAB recordings** from the provider's [public Google Drive](https://drive.google.com/drive/folders/1Ul3F-i-szqncYjdr7SBZS-g7-fdw6eT0): 30 direct-microphone (DM) + 30 parabolic-mirror microphone (PM), each 500,000 samples at 20,000 Hz (25 seconds).
- Independently downloaded FSTF's pinned 75,321,462-byte original ZIP, matching SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d`; retrieved and SHA-verified 45 Ottawa source microphone recordings. The two preselected training-feature hashes match Phase VII-U.
- Evaluated the **previously frozen** 4-class source-only SVM on 30 DM and 30 PM AHU recordings, without adapting the classifier.
- Conducted the separate, explicitly **exploratory** 9-fold leave-one-physical-bearing-out (LOBO) location-classification study on 27 defective DM recordings. No healthy classification is measured in this internal LOBO task.
- Indexed official GUET/MCAD multi-condition acoustic dataset metadata: 5 Mendeley v1 dataset IDs, 225 proprietary `.bkc` recordings, ~53.09 billion catalogued bytes; a download range returned HTTP 403 and no audio was decoded.
- Frozen test, data acquisition protocol and *complete per-record* predictions and source SHA-256 values on the research branch.

## Measured results (NOT production accuracy)

| Protocol / model | Correct / original recordings | Macro-F1 | Important limit |
|---|---:|---:|---|
| **AHU DM external**, FSTF+Ottawa trained, hybrid | 8/30 = **26.7%** | 0.1333 | All three healthy samples false alarm |
| AHU DM external, normalized envelope | 4/30 = **13.3%** | 0.1008 | All three healthy samples false alarm |
| AHU **PM** external, frozen hybrid | 9/30 = **30.0%** | 0.1216 | Same physical specimens, different microphone arrangement |
| AHU PM external, normalized envelope | 6/30 = **20.0%** | 0.1429 | All three healthy samples false alarm |
| **AHU DM within-site LOBO**, hybrid | 19/27 = **70.4%** | 0.6901 | 9 held-out defective bearing specimens, no healthy |
| AHU DM within-site LOBO, normalized envelope | **22/27 = 81.5%** | **0.8123** | Only three physical defective bearings per fault location |

This distinction is the headline finding: **an apparently good specimen-disjoint within-rig result does not imply transfer from a different source laboratory**.

## Independent unit and ground truth

The provider describes nine defective bearings (3 fault locations × 3 defect mechanisms) and a healthy condition, under 600, 900 and 1,200 RPM with 5 kN nominal load. Repeated speed recordings of one physical bearing are never independent specimens. Healthy appears to have **one reference specimen**, insufficient for a credible healthy holdout. AHU supports identifying which **bearing element is defective** (ball/inner/outer), not which of several bearings within an assembled motor is physically defective. No drivetrain component localization success is claimed.

## Run

```bash
python -m pip install -r requirements.txt
# Grouped nine-fold test; downloads 30 DM files, verifies frozen SHA-256 values.
python run_ahu.py --mode lobo --cache private_ahu_cache --out new_lobo_results.json
# Full source-trained external test; downloads all 60 files and both source datasets.
python run_ahu.py --mode all --cache private_ahu_cache --out new_full_results.json
# If you already possess the verified FSTF ZIP:
python run_ahu.py --mode all --fstf-zip path/to/verified_fstf.zip
# No web/download needed for developer regression checks.
python -m unittest discover -s tests -v
```

The runner retrieves an immutable historical `results_measured.json` manifest (and the exact frozen VII-S source loader, SHA-256 pinned), or can use `--reference path/to/results_measured.json` downloaded from [GitHub](https://github.com/ASumit30/Echo-Load/blob/research/phase-vii/research/phases/vii-w-online/results_measured.json). The raw `.mat` bytes are intentionally **not in this ZIP or GitHub**. The source provider has not published an explicit LICENSE in the cited GitHub repo; verify permissions before redistribution.

### Reproducibility status

Actual scientific measurements and 60/60 SHA checks passed in the isolated research environment. **The committed, published runner has also passed a fresh independent end-to-end replay**, downloading AHU files anew and reproducing every specimen-LOBO and source-trained external prediction. The 30-file DM-only replay finished with matching 19/27 and 22/27 results; the complete replay reproduced all four 30-file external configurations plus both LOBO results. Both frozen source feature hashes matched. The 21 offline contract tests passed separately. See [replay verification](REPLAY_VERIFICATION.json). Source-provider availability may still fluctuate on future runs.

## Source evidence

- [AHU bearing dataset (author GitHub)](https://github.com/Lab-of-AMFD/AHU-Parabolic-Acoustic-Mirror-Bearing-Dataset)
- [AHU public raw file directory](https://drive.google.com/drive/folders/1Ul3F-i-szqncYjdr7SBZS-g7-fdw6eT0)
- [MCAD dataset paper, published June 2026](https://pmc.ncbi.nlm.nih.gov/articles/PMC13264077/)
- [Five official MCAD Mendeley datasets](DATASET_REGISTRY.md)
- [Open MATLAB `.bkc` reader, BSD-3-Clause](https://github.com/tekniskakustik/readbkc) — **not tested** on MCAD samples.
