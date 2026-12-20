# Replay and integrity status

- Raw acquisition and study executed in an isolated Firecrawl-hosted Python environment, 21 Dec 2026.
- AHU original direct microphone: 30 original MAT files downloaded and individually SHA-256 hashed; shape, sampling rate, finite signal checked.
- AHU original parabolic mirror: 30 corresponding files downloaded and individually SHA-256 hashed; same structural checks.
- FSTF pinned ZIP SHA-256 verified; 24 common-class source files parsed.
- Ottawa source archive: 45 common-class files loaded via official dataset ZIP with per-file SHA-256 verification.
- Frozen VII-U source feature matrix hashes matched before AHU targets predicted.
- Full predictions from 4 external configurations and 2 within-AHU LOBO configurations are in `results_measured.json` on GitHub.
- Independent end-to-end replay of the **packaged** runner is **not yet verified**. Offline contract/regression tests do not substitute for that replay.
- MCAD: official API metadata audited; source binary access **blocked** (HTTP 403), source waveforms **not** decoded, no scores claimed.
- Original third-party .mat/.bkc data are not redistributed in ZIP or GitHub, because AHU's raw-file reuse license is unclear and MCAD raw samples were not accessed.
