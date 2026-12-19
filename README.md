# Echo-Load

**Acoustic fingerprinting for non-invasive condition monitoring of electrical machines.**

An engineering research project by A Sumit Ranjan, combining digital signal processing, physics-informed acoustic analysis and optional AI-assisted interpretation.

> Current release: v0.1.0 working web prototype. ELAAF v2.1 is an experimental research architecture, not a deployed or industrially validated engine.

## Unified development direction

Echo-Load retains its existing lightweight, offline-capable DSP engine while investigating advanced acoustic fingerprints for fans, motors and pumps.

| Diagnostic mode | Approach | Status |
|---|---|---|
| Classic | FFT, RMS, spectral features and healthy-reference comparison | Existing prototype |
| Advanced | RPM/order analysis, harmonic residuals, envelope/transient specialists and calibrated anomaly fusion | Research candidate |
| Hybrid AI | DSP and validated ELAAF evidence with optional GPT interpretation | Proposed unified mode; optional GPT interpretation already exists in prototype |

### Research architecture

Audio acquisition → signal quality → original DSP + ELAAF → calibrated diagnostic assessment → optional GPT interpretation → dashboard/report.

Candidate modules: ECHO-RPM, ECHO-RESIDUAL, ECHO-SPECTRA, ECHO-TREND (CUSUM), and ECHO-FUSION. Integration depends on independent real-world validation.

## Research Lab

Research is maintained separately on the [research/phase-vii branch](https://github.com/ASumit30/Echo-Load/tree/research/phase-vii/research).

- [Research overview](https://github.com/ASumit30/Echo-Load/blob/research/phase-vii/research/README.md)
- [Experimental history](https://github.com/ASumit30/Echo-Load/blob/research/phase-vii/research/EXPERIMENTS.md)
- [Datasets and benchmark protocol](https://github.com/ASumit30/Echo-Load/blob/research/phase-vii/research/DATASETS.md)
- [Unified architecture and integration roadmap](https://github.com/ASumit30/Echo-Load/blob/research/phase-vii/research/UNIFIED_ARCHITECTURE.md)

Nine synthetic experiments have been reported; original scripts and results still require reproducibility review. Acquisition of six MIMII fan/pump archives (~55.22 GB) is in progress. Real industrial benchmarking is pending. No industrial accuracy or scientific novelty is claimed. Electrical load and RPM accuracy require synchronized ground truth.

## Try the prototype
Open public/index.html in a modern browser to upload and analyze real audio or click **Try a simulated fault**. The sample is generated mathematically and explicitly labelled synthetic. No account, API key, or internet connection is required for local analysis. Microphone recording depends on browser permission and a secure context (HTTPS or localhost).

1. Select fan/blower, motor, pump, or transformer.
2. Enter operating context and optional observation.
3. Record or upload at least 3 seconds. The first 30 seconds are analyzed.
4. Upload a verified healthy recording from the same machine and pose under the same operating conditions, or save a verified healthy current recording as reference while in steady-running mode.
5. Review FFT, waveform, signal level, prominent peaks, bands and possible explanations. Export the measured report as JSON.

Local recording and reference are retained in memory for the current page session. Reload to clear them. The exported report contains measurements, the optional model name, selected context and hypotheses, but no raw audio.

## Run locally with the optional GPT server
Node.js 20+ is required; no npm dependencies are needed.

Copy .env.example to .env, set OPENAI_API_KEY and a strong ECHO_LOAD_ACCESS_CODE, then run:

    node --env-file=.env server.js

Open http://localhost:3000. Use the private access code in the GPT section. The key stays on the server. GPT receives the selected audio and diagnostic features only when explicitly requested. The GPT endpoint returns preliminary hypotheses, not a confirmed diagnosis. Use a different provider only by adapting the backend to its documented API.

## Vercel preview
Import this project directory into Vercel as a new project, select Other framework, no build command, output directory public (also specified in vercel.json). Set OPENAI_API_KEY and ECHO_LOAD_ACCESS_CODE in the Vercel environment; OPENAI_AUDIO_MODEL defaults to gpt-6.3-astra. Deploy a private preview and verify /api/analyze. The server validates a 16 kHz mono PCM WAV (3–30 seconds, maximum 960,044 bytes, ~1.28 MB base64). The normal Vercel 4.5 MB request maximum is enough.

This is a private prototype. Before enabling unrestricted public GPT requests, add durable per-account rate limits, quotas, abuse controls, a spending cap/alert, and a clear privacy notice describing the provider's actual data handling. The built-in access code and five requests/minute in-memory limit are sufficient for controlled testing, but serverless instances do not share rate-limit state. No audio logging/storage is implemented by this application; upstream handling is subject to its account settings and terms. The OpenAI Responses call uses store:false.

## Algorithm
- Decode input with the browser Web Audio API, resample to 16 kHz mono, limit to 30 seconds.
- Remove frame DC offsets, apply Hann window to 8192-sample frames at 50% overlap, FFT and average squared spectral magnitudes. Nominal bin spacing 1.953125 Hz. Analyze/promote peaks from 20 Hz to Nyquist; relative dB spectrum uses each clip's strongest bin.
- Compute overall AC RMS amplitude in dBFS (relative digital full scale), crest factor, 100 ms window RMS variation, near-full-scale sample fraction and energy in five frequency bands.
- Normalize band energies across 48 log-spaced bins. Reference distance is half the L1 distance between normalized profiles (0–1). A 25% heuristic flag is experimental; different speed, load, microphone or background alone may cause changes. It is not a health rating or a calibrated probability.
- Candidate explanations are rule-based, influenced by the selected device and user observations. There is no trained fault classifier, measured diagnostic accuracy, or guarantee of identifying a specific failed component.

## Research and validation
See RESEARCH.md. Test with repeated known-condition recordings and independent machine-level train/test split before attempting fault labels. Never induce unsafe defects or record close to exposed live or moving equipment.
