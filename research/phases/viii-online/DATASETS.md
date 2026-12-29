# Online dataset assessment

## Sources measured in this phase

| Source | Public record | Use and limitations |
|---|---|---|
| IM-VACD v2 | [Sehri, DOI 10.17632/yc8yhg5xjd.2](https://doi.org/10.17632/yc8yhg5xjd.2), CC BY 4.0 | 128 original rigid-mount CSVs selected from the 256-file published metadata reserve. Audio is column 1. Labels, physical motor and acquisition conditions may be confounded. Four speed settings and two loads are repeated measurements, not 16 independent motors. The provider page says 42 kHz, whereas these files declare a 44.1 kHz setting and report variable effective rates. See [amendment](AMENDMENT.md). |
| BLDC motors v1 | [Prieto Estacio, DOI 10.17632/j4yr5fmhv4.1](https://doi.org/10.17632/j4yr5fmhv4.1), CC BY 4.0 | All 43 original WAVs recovered and SHA-256 checked against v1 metadata. The provider describes four motors. Healthy/propeller folders use M1 and M2 IDs at 14 matching filename speeds. Bearing files are all under M4 with no matching healthy M4 in the archive. One WAV header reports 44.1 kHz, while 42 report 16 kHz. All WAVs are stereo and the first channel was used. |

## Other online candidates

| Source | Finding | Status |
|---|---|---|
| [MIMII DG bearing](https://zenodo.org/records/6529888), CC BY-NC-SA 4.0 | The original bearing archive has a published 772.3 MB size and MD5 `6381a00f9efc0ced779c8ad847e4ff59`. The [dataset article](https://arxiv.org/abs/2205.13879) describes speed and microphone-position domain shifts. It is an anomaly dataset and does not by itself establish exact component location. | Direct official archive request returned HTTP 403 here. No recording was downloaded or evaluated. This is distinct from the six older MIMII archives previously discussed. |
| [Journal Bearing Fault Detection](https://doi.org/10.17632/x2hrn4vfrt.1), CC BY 4.0 | One vertical motor-pump rig, acoustics and other sensors at 25.6 kHz. The provider says faults were introduced at bearing B. A dataset where faults occur only at B cannot establish discrimination between faults at A and B. The inner `data.zip` is 6,839,552,868 bytes, SHA-256 `487a8564a2e9ad5c8ff49404d28981db61009b3cd270213fb66eb046d098e793`. | Downloaded and matched the provider hash. Ten TDMS files and two audio channels each were evaluated under the [journal plan](JOURNAL_PLAN.md). Filename-to-fault labels remain provisional. |
| [SUBF v2](https://www.kaggle.com/datasets/sumairaziz/subf-v2-0-dataset-bearing-faults-sound-data) | Provider page lists sound recordings for normal, inner- and outer-race states and CC BY-NC-SA 4.0. The page says 6,480 ten-second segments and 11.71 GB. High segment counts must not be treated as independent bearings or machines. | Metadata lead only. Original continuous-recording and specimen grouping still need verification before a split or performance claim. |
| [UOEMD-VAFCVS](https://doi.org/10.17632/msxs4vj48g.1) | An Ottawa induction-motor dataset with vibration and audio on eight motors and multiple fault types. | Metadata lead only. Its rig/motor lineage may overlap IM-VACD and UORED. Establish provenance before calling it independent. |
| [MCAD](https://doi.org/10.1016/j.dib.2026.112919) | Five bearing states over speed and load combinations, using one test rig. | Previously decoded and tested in VII-Y and VII-Z. Not an untouched final source. |

DCASE Phase 3 input is a mirror of the [DCASE 2020 development data](https://zenodo.org/records/3678171). The checked local WAV hashes establish equivalence to the earlier audit, not to a separately verified primary archive. Its stated licence is CC BY-NC-SA 4.0. No raw third-party recordings are committed here.
