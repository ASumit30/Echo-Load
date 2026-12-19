# Echo-Load — Unified Architecture

Status: proposed, not implemented or validated. 20 December 2026.

## Objective
Preserve the working v0.1.0 web prototype and upgrade its scientific core with experimentally validated ELAAF v2.1 components. Do not replace working functionality or modify production during research.

## Pipeline
Audio acquisition (microphone or WAV) -> signal quality assessment -> parallel original DSP and ELAAF research engines -> calibrated diagnostic fusion -> optional GPT interpretation -> dashboard and report.

| Original DSP engine | ELAAF candidate engine |
|---|---|
| FFT, RMS, frequency peaks, waveform | ECHO-RPM, rotational-order analysis |
| Healthy-reference comparison | ECHO-RESIDUAL, calibrated healthy distributions |
| Crest factor and spectral features | ECHO-SPECTRA, envelope and transient specialists |
| Rule-based hypotheses | ECHO-FUSION, empirical tail scores and joint calibration |
| Existing recording and export | ECHO-TREND, CUSUM for continuous monitoring |

Retain offline processing, existing UI, recording and export. GPT is optional, requires explicit consent for external audio transmission, and provides hypotheses rather than confirmed diagnoses. Keep rule-based explanations supplementary. Reject unreliable inputs and abstain where evidence is insufficient.

## Proposed diagnostic modes
- Classic: existing lightweight DSP and healthy-reference comparison.
- Advanced: validated ELAAF components with calibrated anomaly scores and uncertainty.
- Hybrid AI: DSP plus validated ELAAF evidence and optional GPT interpretation.

## Integration gates
1. Phase VII: benchmark original DSP and proposed ELAAF on MIMII fan/pump data; compare identical held-out recordings, prevent cross-SNR leakage, and separate fitting, calibration and testing.
2. Phase VIII: select components using AUROC, pAUROC, sensitivity at fixed false-alarm rate, uncertainty, latency and ablation studies. Compare GPT-only and hybrid modes on blinded clips if feasible; measure cost and abstentions.
3. Phase IX: build isolated unified diagnostic engine, preserving original functionality and offline operation. RPM and electrical load require independent synchronized ground truth; MIMII alone is insufficient.
4. Phase X: integrate validated components into existing website, test regressions, privacy, performance and deployment readiness before release.

## Current limitations
Nine historical synthetic experiments are reported in EXPERIMENTS.md but not independently reproduced in this repository. Real industrial validation is pending. No accuracy, novelty or production readiness claims. Do not promote rejected AR-residual or GLR replacements without new evidence. No application code or deployment changes are authorized by this document.
