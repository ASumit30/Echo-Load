# Echo-Load — Research Phase VII-O
## Uncertainty-aware acoustic fault fingerprint matching
**Date:** 20 December 2026  
**Status:** Isolated synthetic research benchmark; not an industrial or clinical diagnostic system.

### Executive finding

The **frozen Phase VII-N benchmark was reproduced byte-for-byte** before modifying the candidate experiment. The new Phase VII-O experiment keeps the **same synthetic waveform generator**, machine-configuration splits, independent seeded data, classifier configuration and randomized ±8% RPM-prior error. It evaluates two alternative input representations without modifying Phase VII-N or the deployed application:

1. **Multi-hypothesis speed bank:** Evaluate bearing-fault envelope signatures at nine plausible shaft frequencies (`observed_rpm / 1.08` through `observed_rpm / 0.92`); pool the two largest response values per feature. The 8% uncertainty is *assumed* and coincides with the known artificial perturbation process. No true RPM is passed into the candidate at inference.
2. **Acoustic speed refinement:** Search a prior-defined frequency interval for the strongest raw FFT fundamental, apply local parabolic interpolation, and use that shaft-frequency estimate to compute physics-informed bearing features. Requires an approximate RPM prior and a recoverable 1× shaft tone; this is not a fully blind tacholess system.

### Dataset/protocol

- In-memory synthetic waveforms; 8,192 Hz; 2 seconds each; 1,440 total records across seeds `101`, `202`, `303`.
- Five simulated health/fault classes: healthy, outer race, inner race, rolling element and bearing cage.
- Eight synthetic bearing geometry/speed groups per seed. Train on the first five groups, test on the remaining three. There are **900 training** and **540 held-out** recordings total; 270 held-out recordings for each clean/noisy condition.
- Both the standard and interfering/noisy conditions appear during training. Stress-condition evaluation **does not** mean an unseen noise domain.
- One independent ±8% speed perturbation per recording. Original Phase VII-N generator and random-number draw order preserved. The true-speed models are privileged controls, not deployable candidates.
- Each SVM uses the original fixed StandardScaler + SVC (`C=2`, `gamma='scale'`, `class_weight='balanced'`). No tuning against the held-out recordings was performed.
- The generator itself uses bearing fault-frequency equations. Consequently, it structurally favors physics-informed methods and cannot establish real-world fault-discrimination accuracy.

### Main results: macro-F1 (mean of three seeds)

| Model | Standard conditions | Noise + interference |
|---|---:|---:|
| Frozen FFT + SVM | 40.57% | 24.42% |
| Frozen envelope + SVM | 71.05% | 44.68% |
| Frozen physics + SVM, **true RPM** | 99.26% | 54.90% |
| Frozen physics + SVM, perturbed RPM | 56.81% | 23.29% |
| Frozen hybrid, **true RPM** | 100.00% | 58.69% |
| **Frozen hybrid, perturbed RPM (primary comparator)** | **79.00%** | **46.59%** |
| Physics + SVM, RPM bank | 97.71% | 48.31% |
| **Hybrid, RPM bank** | **99.27%** | **52.18%** |
| Physics + SVM, acoustic RPM refinement | 99.63% | 56.18% |
| **Hybrid, acoustic RPM refinement** | **100.00%** | **58.34%** |

Noisy macro-F1 differences against frozen perturbed-RPM hybrid: +5.59 percentage points for RPM bank; +11.75 percentage points for acoustic RPM refinement. These changes are **synthetic-only**, with only three seeded replicas; do not claim statistical significance or real-machine superiority.

### Held-out negative control: suppress the shaft fundamental

To investigate whether the RPM refinement is exploiting an unrealistically clean shaft-frequency tone, the **held-out signals only** were Fourier-notched at ±1.25 Hz around the simulator's true 1× rotational frequency. The simulator's true RPM is used **only to create this adversarial test waveform**, not by any diagnostic method. Training data and models are unchanged. The ablation is an artificial controlled manipulation, not a calibrated microphone or real-world noise model.

| Trained method | Original noisy test | Notched noisy test | Original standard test | Notched standard test |
|---|---:|---:|---:|---:|
| Frozen hybrid, perturbed RPM | 46.59% | 45.31% | 79.00% | 77.72% |
| Hybrid, RPM bank | 52.18% | **53.47%** | 99.27% | 100.00% |
| Hybrid, acoustically refined RPM | **58.34%** | **41.84%** | 100.00% | 60.20% |

**Interpretation:** the acoustically refined approach is highly vulnerable to loss of its clean fundamental. The bank is the more stable **candidate in this particular ablation**, although it is not necessarily a robust system under independent noise, multi-source interference, unknown geometries, missing priors, or real machinery.

### RPM estimator diagnostic audit

On the 540 unnotched held-out recordings, the median prior absolute error is about 3.86–3.88%. The acoustic refinement produced median absolute shaft-frequency error about **0.016% (standard)** and **0.019% (interference)**, and 100% of these synthetic recordings were within 2% of the known rotational rate. These unexpectedly excellent values are almost entirely explained by the generator including a stable, strong 1× sine tone. In the shaft-tone-ablation test the refined RPM error increased to roughly 4–5% median, demonstrating the fragility of this favorable artificial condition. **This is not evidence of ≤2% RPM accuracy on real motors.**

### Practical diagnostic conclusion

This phase only classifies **bearing fault mechanisms** among five predefined classes. It does not identify which physically distinct component of an arbitrary motor/pump/fan is damaged. It does not infer physical root cause, fault severity, electrical current or power, detect compound/unknown faults, calibrate diagnosis probabilities, or determine whether a machine is safe to operate. No real faults were diagnosed.

The best *numerical* result is the acoustically refined hybrid on the unmodified synthetic benchmark; the best *observed resistance to the missing-fundamental manipulation* is the frequency-bank hybrid. Neither was selected or shipped as a production replacement.

### Reproduction instructions

From the extracted archive's root:

```bash
python -m pip install -r requirements.txt
python -m unittest -v phase_vii_n_original/test_fingerprints.py
python -m unittest -v test_vii_o.py
python vii_o_benchmark.py
```

The script regenerates `results.json`, `predictions.csv`, `rpm_predictions.csv`, and console summary deterministically, using the original VII-N generator imported in `phase_vii_n_original/benchmark.py`. The original frozen VII-N `results.json` and `predictions.csv` are kept in the package for comparison and provenance. Results include seed-specific confusion matrices, noisy/standard splits and the missing-fundamental negative control. File hash information is in `SHA256SUMS.txt`.

### Research limitations and decisions

- Physically separate motors or bearing identities are **not** represented by the eight synthetic geometry groups. Held-out geometry groups are not a substitute for cross-machine evaluation.
- The known ±8% prior bound gives the bank privileged information about the synthetic error model. Unknown or underestimated prior uncertainty can break the method.
- True shaft frequency is known to the generator, and the physical signature model uses the same defect-rate equations. This creates synthetic design bias.
- The SVM feature representation includes both spectral and envelope signatures in all hybrid models. No learned acoustic embedding or neural baseline was benchmarked here.
- Raw acoustic levels, geometry and noise models are simplified; no guaranteed cross-domain behavior.
- The score called peak prominence is an uncalibrated heuristic, **not a trustworthy confidence score**; no 'unknown' abstention classifier was implemented.
- Four original Phase VII-N tests and six VII-O regression tests pass. The original archive's result and prediction files match a fresh VII-N rerun byte-for-byte.
- No dataset was fetched, no external API was called by the benchmark, and there were **zero real-world audio recordings** in this evaluation.
- No changes to GitHub, production website, main branch or Vercel.

### Recommended next experiment

Proceed to a **real microphone-only fault-classification dataset**, preferably the Ottawa bearing set, using bearing-identity and acquisition-group separation. Evaluate the frequency bank and acoustically refined alternative against the frozen VII-N baselines, and add a genuinely independent RPM estimator where ground-truth rotational speed is available. Include a test with an absent fundamental, domain shift, background interference, and unknown-fault abstention. Avoid promoting any model based on synthetic scores.

### Context and primary dataset sources (not used as experiment data)

- [University of Ottawa rolling-element acoustic dataset](https://data.mendeley.com/datasets/y2px5tg92h/3)
- [University of Ottawa motor acoustic dataset](https://data.mendeley.com/datasets/msxs4vj48g/1)
- [MaFaulDa test rig and labels](https://www02.smt.ufrj.br/~offshore/mfs/page_01.html)
