# Echo-Load — Research brief
19 December 2026

## Project foundation
The original November 2026 Echo-Load report proposed non-invasive recording of electrical machines and FFT-based operating-state identification (off, startup, steady running, different loads). It explicitly described a concept-stage system and lacked measured accuracy. The web prototype now implements the initial audio analysis and healthy-reference comparison. Fault hypotheses remain experimental.

## Recent GPT demonstration
On 13 December 2026, @atareh posted that GPT-6.3 Astra identified a worn outer constant-velocity joint from a vehicle recording. The same author reported four correct first guesses on five further clips and the correct cause as a second guess on the fifth. The post was followed by the launch of CarNoise.app on 14 December. These are self-reported demonstrations rather than a controlled accuracy study; the source and independence of recordings, labels and selection criteria are unknown.

Original post: https://x.com/atareh/status/2132229301802295714
Archived post and launch: https://www.teapaw.org/atareh/status/2132229301802295714
Secondary coverage: https://motorillustrated.com/chatgpt-car-noise-diagnosis/204808/
Another demonstration: https://www.evalcases.com/cases/car-engine-sound-diagnosis-demo

OpenAI documents raw audio analysis by GPT-6.3 Astra via Responses API, including WAV input in a data URL. Audio can include ambient sounds. This establishes API compatibility, not machine-specific fault accuracy.
https://developers.openai.com/api/docs/guides/audio-understanding
https://developers.openai.com/api/docs/models/gpt-6.3-astra

## Existing research and products
- MIMII (2019) records normal and anomalous valve, pump, fan and slide-rail sounds, including industrial background noise. Its data are CC BY-SA 4.0. https://zenodo.org/records/3384388
- MIMII DG (2022) addresses changes in operating and environmental conditions for multiple machine types. https://zenodo.org/records/6529888
- DCASE 2026 Task 2 explicitly studies noise-resistant anomaly detection using near and distant microphones. Evaluations include AUC/pAUC and precision/recall/F1 for thresholded decisions. https://dcase.community/challenge2026/task-first-shot-unsupervised-anomalous-sound-detection-for-machine-condition-monitoring
- Resonyx offers phone-based acoustic classification and user feedback in a professional setting. https://www.resonyx.ai/mobile
- CarNoise.app targets vehicle-noise diagnosis. https://carnoise.app

## Evidence-based candidate features
FFT identifies tones and harmonics; RMS measures recording level; crest factor and short-time RMS variation reflect impulsiveness and nonstationarity. These are features for exploration, not universal failure signatures. Frequency signatures depend on speed, component geometry, microphone characteristics and background.
- Fan noise can be associated with bearings, imbalance, airflow and structural issues. https://www.fantech.com.au/images/Catalogue/Warranty.pdf
- Pump cavitation can produce gravel-like rattling, but other pump noises can sound similar. https://www.ksb.com/en-global/centrifugal-pump-lexicon/article/cavitation-noise-1117466
- Transformer magnetostriction can create hum at twice mains frequency; by itself that tone is compatible with ordinary operation. https://www.hubbell.com/acmeelectric/en/faq-examples
- Bearing-specific spectral frequencies depend on rotational speed and bearing geometry; vibration and envelope analysis are established approaches. https://skftechnicalsupport.zendesk.com/hc/en-us/article_attachments/360042513054

## Architecture and cost
Static frontend handles capture, resampling, FFT and heuristic assessment privately. Optional Vercel/Node API receives a short WAV and measurements, authenticates a private tester, and invokes GPT-6.3 Astra. No dedicated server or database is needed for local use. Hosted GPT interpretation requires a server-side API credential and metered OpenAI API use.

OpenAI standard short-context pricing on 19 Dec 2026: $8 per million input tokens and $40 per million output tokens. Audio is billed at approximately 1,200 input tokens/minute. A 30-second sound costs around $0.0048 for audio input alone. A small prompt and 500 output tokens bring a request into the order of a few US cents; actual billing also includes reasoning tokens and can vary. ChatGPT Plus does not provide included API credits.
https://developers.openai.com/api/docs/pricing
Vercel standard request size is 4.5 MB: https://vercel.com/docs/functions/limitations

## Validation plan
1. Start with one fan and one low-voltage supervised lab motor. Record 5–10 seconds per clip under motor-off, startup, steady speed and controlled safe load conditions. Repeat across sessions and at measured distances, recording machine ID, operating state, speed, recording device and environment.
2. Collect a minimum pilot set of 30–50 recordings per operating state; this is an engineering target, not a statistically guaranteed sample size. Add known healthy samples from different units. Use only documented, technician-confirmed naturally occurring faults or labelled public data.
3. Build a simple log-mel / spectral feature nearest-neighbor or Mahalanobis anomaly detector using healthy data. Use MIMII/DCASE fan and pump datasets for reproducible benchmarking.
4. Split by physical machine and recording session to prevent leakage. Evaluate ROC-AUC/pAUC, precision, recall, false alarms, coverage of abstentions, and fault-class confusion matrix only if reliable labels exist.
5. Compare DSP-only, GPT-only and hybrid predictions on blinded identical test clips. Require the model to abstain on low-quality and unsupported cases. Measure latency and actual costs, and verify diagnoses with an independent technician.
6. Expand device support only after evidence supports the new categories. The opportunity is validated, affordable electrical-machine monitoring rather than claiming novelty from generic audio analysis.
