# Phase VIII-L: bearing-grouped Ottawa anomaly evaluation

**Date:** 2 January 2027. **Status:** exploratory research, not a deployment validation.

## Verdict

The promising FFT result on the prior KAIST rig did **not** transfer to the 20 Ottawa bearings under the prespecified source-model and target-calibration protocol. Using the 0.1 V-to-PCM gain, where no samples clipped, the pump-trained FFT kNN had AUROC **0.099** on Ottawa; its fault score exceeded its own healthy-bearing score in just **1 of 40** paired comparisons. With target-normal calibration it alarmed on **0/40 fault recordings and 4/20 healthy recordings**. At its unchanged source threshold it alarmed on **40/40 faults and 20/20 healthy recordings**. A high fault count is therefore not useful here without its false-alarm count.

The audited frozen specialist-fusion source models both alarmed on **0/40 fault recordings and 0/20 healthy recordings** under both gain assumptions and both threshold conditions. Extended-rank and robust-log transformations also recorded **0/40 target-calibrated fault alarms** for both source models and both gains. This is evidence of failure on this dataset and these operating conditions, not proof that all acoustic anomaly detectors fail on all machines.

This experiment revisits Ottawa: previous Echo-Load phases examined the same dataset and its labels. Its **20 specimens share one experimental rig and microphone**. There are 20 healthy and 40 fault recordings, not 60 independent machines; fault stages are paired within bearing. It cannot establish cross-machine or factory generalization. The audited experiment-009 specialist fusion is a frozen component, not a complete end-to-end replay of every part of ELAAF v2.1.

## Data, grouping and limits

Sehri and Dumond's [UORED-VAFCLS dataset, version 5](https://doi.org/10.17632/y2px5tg92h.5), contains a healthy, developing-fault and faulty recording for each bearing ID. The [primary dataset article](https://pmc.ncbi.nlm.nih.gov/articles/PMC10331275/) documents a **voltage** microphone channel and the load discrepancy for ball-fault recordings. All 60 original MAT files matched both their publisher SHA-256 and the prior VII-Y frozen registry. Each original is approximately 10 seconds at 42 kHz; only a fixed central two-second microphone interval was processed. Predicted scores use acoustic features only.

The [protocol](PREREGISTRATION.md) was committed as `380b7c09c350f5cd4b7e0d1329f55c760750a313` before this phase opened target waveforms. Two preselected transformations treated 1 V as either 1.0 or 0.1 of normalized PCM full scale. The mapping to the source device's microphone gain is unknown; these transformations are assumptions, not calibrated sound pressures. No samples clipped at gain 0.1. At gain 1.0, **all 32,000 resampled samples of one healthy window, `H_2_0.mat`, clipped**, and no other window clipped. Both gain results are retained below.

Two fixed DCASE source models were recreated using 24 source fit, 12 source score-normalization and 12 source calibration recordings each. Archived specialist scores and prior Phase VIII source predictions and thresholds replayed successfully. Source-only alarm thresholds used the old 12-recording source calibration at alpha .10. For target-normal calibration, each test fold contained either the odd or even bearing IDs, with the other ten bearings' **healthy** records supplying calibration scores. Each bearing's three records stayed in its test fold. No fault data or labels entered calibration. The maximum calibration score was used at alpha .10; strict `>` applied.

The model, score normalization and features stayed source-trained. Target calibration uses extra target-normal data, so it is a different assumption from the source-only condition. The two folds reuse the same 20 healthy records in opposite roles; their pooled false alarms are dependent. All bearings also share a rig. Consequently no nominal 10% false-alarm guarantee is asserted. The nominally 0.05 source cutoff is infinite with only 12 calibration records.

## Prespecified results

For each gain, both source families and all five methods are shown. AUROC describes ranking of these 60 records and is identical across the two threshold conditions. `Any` means the number of bearing IDs whose developing or faulty recording triggered under the target-calibrated threshold. It is **not** a count of independent machines.

| Gain | Source | Method | AUROC | Source fault hits | Source healthy alarms | Target-calibrated fault hits | Target-calibrated healthy alarms | Target-calibrated any fault per bearing |
|---:|---|---|---:|---:|---:|---:|---:|---:|
| 1.0 | fan | frozen | 0.439 | 0/40 | 0/20 | 0/40 | 0/20 | 0/20 |
| 1.0 | fan | extended rank | 0.501 | 22/40 | 9/20 | 0/40 | 1/20 | 0/20 |
| 1.0 | fan | robust log | 0.497 | 24/40 | 11/20 | 0/40 | 1/20 | 0/20 |
| 1.0 | fan | FFT kNN | 0.373 | 40/40 | 20/20 | 0/40 | 3/20 | 0/20 |
| 1.0 | fan | log-Mel autoencoder | 0.573 | 40/40 | 20/20 | 2/40 | 3/20 | 1/20 |
| 1.0 | pump | frozen | 0.432 | 0/40 | 0/20 | 0/40 | 0/20 | 0/20 |
| 1.0 | pump | extended rank | 0.441 | 5/40 | 3/20 | 0/40 | 1/20 | 0/20 |
| 1.0 | pump | robust log | 0.323 | 11/40 | 11/20 | 0/40 | 1/20 | 0/20 |
| 1.0 | pump | FFT kNN | 0.289 | 39/40 | 20/20 | 0/40 | 3/20 | 0/20 |
| 1.0 | pump | log-Mel autoencoder | 0.450 | 34/40 | 16/20 | 0/40 | 5/20 | 0/20 |
| 0.1 | fan | frozen | 0.460 | 0/40 | 0/20 | 0/40 | 0/20 | 0/20 |
| 0.1 | fan | extended rank | 0.510 | 22/40 | 9/20 | 0/40 | 1/20 | 0/20 |
| 0.1 | fan | robust log | 0.500 | 23/40 | 10/20 | 0/40 | 1/20 | 0/20 |
| 0.1 | fan | FFT kNN | 0.113 | 40/40 | 20/20 | 0/40 | 4/20 | 0/20 |
| 0.1 | fan | log-Mel autoencoder | 0.191 | 40/40 | 20/20 | 1/40 | 5/20 | 1/20 |
| 0.1 | pump | frozen | 0.432 | 0/40 | 0/20 | 0/40 | 0/20 | 0/20 |
| 0.1 | pump | extended rank | 0.441 | 5/40 | 3/20 | 0/40 | 1/20 | 0/20 |
| 0.1 | pump | robust log | 0.329 | 11/40 | 10/20 | 0/40 | 1/20 | 0/20 |
| 0.1 | pump | FFT kNN | 0.099 | 40/40 | 20/20 | 0/40 | 4/20 | 0/20 |
| 0.1 | pump | log-Mel autoencoder | 0.108 | 40/40 | 20/20 | 0/40 | 4/20 | 0/20 |

Both autoencoders reached the 50-iteration training cap with convergence warnings; they are fixed research baselines, not fully tuned reference models. For target-calibrated frozen, extended-rank, robust-log and FFT, each defect family individually scored **0/10 fault recordings** in all four source/gain combinations. At gain 1.0, target-calibrated fan autoencoder detected two outer-race recordings, both stages of bearing 10. At 0.1 it detected one outer-race recording from bearing 8. Repeated stages are not independent specimens.

In the prespecified load-confound sensitivity subset, all stages of ball-family bearings 11–15 were removed **from reporting**, with the original 20-bearing calibration construction held fixed. Fifteen healthy and 30 fault recordings remain. Target-calibrated pump FFT still recorded **0/30 fault alarms** and **4/15 healthy alarms** at gain 0.1; its AUROC was **0.060**. This reduces one known load confound, but speed, session, sensor and other operating differences remain.

## Post-hoc offset investigation

After viewing the primary results, we found the 4–6 s interval of `H_2_0.mat` had a mean around **1.698 V** and was fully clipped under gain 1.0. No reason for the offset is established. At that gain it was the highest-scoring healthy sample for both FFT source models, and thus set one fold's maximum threshold. The follow-up [plan](POSTHOC_PLAN.md), committed as `e3d3883c674bf556513646ac7783d54237e380c3` before computing the new scores, subtracts each target interval's own mean, retaining all recordings, gains, groups, methods and thresholds. The source models are unchanged; this is target-only preprocessing on an already examined dataset.

Mean subtraction eliminated the observed clipping. For the fan FFT at gain 1.0, the affected fold's calibration threshold fell from **624.7 to 160.4** score units, but the overall target-calibrated result remained **0/40 fault hits and 3/20 healthy alarms**. For pump FFT at gain 0.1, the result remained **0/40 and 4/20**. This diagnostic shows that an input offset can distort a threshold; correcting that offset alone did not resolve FFT transfer failure in these conditions. Other methods changed slightly: see [all post-hoc predictions](centered_results.json). This is not evidence that mean subtraction improves future detection.

## Why the fold false-alarm counts need care

A further post-hoc [scalar simulation](simulation.py) illustrates the specific two-fold rule. In each of 50,000 trials, it generates 20 independent continuous standard-normal scores, puts ten in each group and compares each score to the maximum of the other group. The average alarm rate was **9.05%**, near the theoretical **1/11 ≈ 9.09%** for an individual held-out score. But **0/50,000 trials had zero alarms**: the largest of the 20 scores must exceed the other group's maximum. By contrast, an independent Bernoulli model with the same per-score probability produced zero alarms in **14.79%** of simulated trials. About **21.08%** of the two-fold trials produced three or more alarms.

The simulation is an IID mathematical example, not audio and not an estimate of this rig's real false-alarm probability. It demonstrates that treating the 20 cross-fitted decisions as independent can give a misleading impression of uncertainty. More independent normal recordings, separate calibration and test sessions, and additional rigs are needed.

## Reproducibility and next decisions

- [Code, dependency lock and exact commands](README.md); [primary scores and alarms](results.json); [post-hoc scores and alarms](centered_results.json); [simulation output](simulation_results.json).
- Both primary and centered end-to-end runs matched independent same-environment replays byte for byte. Eight regression tests passed. Source models and archived audit scores were checked in each run.
- The next online research task should test a **separate public source with multiple machines and independent normal sessions**, and investigate a source-matched/local-normal baseline without using its test faults for tuning. Do not select a detector solely because it won on KAIST or Ottawa.
- A deliberately specified new dataset is still required for a final independent evaluation. Public data and simulation alone cannot validate performance at a particular future field installation.
