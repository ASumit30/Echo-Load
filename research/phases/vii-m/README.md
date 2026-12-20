# Phase VII-M — physics-informed fault fingerprints (proposal)

**Status: mathematical design only; no new independent diagnosis accuracy measurement in VII-M.**

For bearing ball count `n`, shaft frequency `f_r`, ball diameter `d`, pitch diameter `D` and contact angle `theta`:

- `BPFO = n*f_r/2 * (1 - d/D*cos(theta))` (outer race)
- `BPFI = n*f_r/2 * (1 + d/D*cos(theta))` (inner race)
- `BSF = D*f_r/(2*d) * (1 - (d/D*cos(theta))**2)` (ball spin)
- `FTF = f_r/2 * (1 - d/D*cos(theta))` (cage)

Potential machine features include 1x rotational order (imbalance), 1x/2x harmonics (misalignment), electromagnetic harmonics and slip modulation (rotor/stator), blade-pass frequency (fan) and broadband impulsive cavitation signatures (pump). These are **not uniquely identifiable faults from sound alone**; bearing geometry, speed ground truth, machine context and supporting measurements may be necessary. Avoid inferring a physical location from a single microphone source without independent reference measurements.

Planned architecture: **ECHO-CLEAN -> ECHO-RPM -> FFT / order / envelope DSP -> ECHO-FUSION -> ECHO-LOCATE -> ECHO-DIAGNOSE -> ECHO-TRUST / unknown abstention**. No novelty claim. Later VII-N to VII-R measured separate candidates rather than demonstrating this full architecture.
