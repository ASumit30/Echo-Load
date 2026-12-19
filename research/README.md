# Echo-Load Research Lab
Snapshot: 20 December 2026. Research only; no application changes.
Objective: non-invasive acoustic condition monitoring of rotating electrical machines. Electrical load and RPM estimation require independent ground truth.
## Research phases
I Literature and dataset survey; II physics-informed framework; III multimodal datasets and benchmark design; IV tacholess order tracking; V domain adaptation and uncertainty; VI candidate architecture; VII synthetic experiments and real-data acquisition.
## Candidate ELAAF v2.1
Signal quality -> ECHO-RPM harmonic evidence -> rotational order and absolute-frequency features -> ECHO-RESIDUAL harmonic reconstruction -> ECHO-SPECTRA envelope/transient features -> separate harmonic and transient specialists -> empirical healthy-reference tail-score normalization -> max fusion -> independent threshold calibration. CUSUM is a candidate for continuous monitoring.
All components are exploratory. No industrial accuracy, novelty or deployment readiness established.
See EXPERIMENTS.md and DATASETS.md. Historical experiment figures are transcribed from research conversation, not independently rerun or audited for this commit. Raw scripts and outputs are not included in this snapshot.