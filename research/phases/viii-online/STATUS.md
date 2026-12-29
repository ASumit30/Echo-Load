# Online research progress

This is a research status record. The categories below describe the work completed in this phase and the remaining evidence, not deployment approval.

| Track | Work completed | Remaining |
|---|---|---|
| Public data search | Located and assessed multiple audio datasets, including IM-VACD, BLDC motors, MIMII DG and a journal-bearing rig. | Verify specimen identities, sensor locations and licences for any further source. The MIMII DG original archive returned HTTP 403. |
| Data preparation | Verified 128 IM-VACD CSVs, all 43 BLDC WAVs and the 6.84 GB journal archive against provider metadata. Analysed ten journal TDMS originals. | Obtain truly independent groups with known healthy and fault identities. The large archives are private cache inputs, not committed to Git. |
| Anomaly and calibration | Replayed two frozen source folds and tested frozen, extended rank, robust log, FFT kNN and log-Mel AE on three external targets. | The frozen alarm missed all 112 IM-VACD faults. Alternatives exhibited substantial false alarms or missed faults. No method is validated for deployment. |
| Domain shift | Compared two source families with external motor and pump recordings, plus fixed synthetic shifts. | Identify causes with controlled source groups and evaluate candidates on new rigs without retuning to tests. |
| Bearing classification | Phase VII-Z evaluated normal/inner/outer transfer. | Results remain weak, especially inner-race recall. This phase tests binary alarms, not bearing-element classification. |
| RPM | Compared the frozen search with a recorded RPM channel in ten journal files and two microphones. | Verify the reference sensor independently and test more machines, ranges and operating conditions. The existing search failed the low-speed group. |
| Physical position | Identified a public rig with fault conditions described at bearing B and two sound-pressure channels. | Positions of these channels are not verified, and no A-fault comparison is available. Installed-component localization remains untested. |
| Unknown faults | Added six labelled motor-fault categories and a separate propeller-fault dataset without target fitting. | More independent specimens, compound faults, unseen states and realistic calibrated abstention remain. |
| Confidence and false alarms | Tested fixed source calibration thresholds and explicit 5% finite-sample limitation. | No target-domain coverage guarantee, validated confidence probability or per-hour false-alarm estimate. |
| Product and paper | All reports and code remain on the research branch. | An app, independent final validation, manuscript review and any real-world pilot remain separate future work. |

[Detailed evidence](REPORT.md)
