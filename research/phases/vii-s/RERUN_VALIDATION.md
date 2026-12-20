# Independent committed-runner replay — Phase VII-S

**Executed:** 20 December 2026. The exact GitHub research script at commit `fc6e9963a12573b1d11a8014bff3e151b949980b` was retrieved directly from `raw.githubusercontent.com`, SHA-256 verified as `d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a`, and executed using Python 3.11.2 in a separate subprocess (`exit code 0`).

The runner downloaded the complete checksum-verified FSTF ZIP and retrieved 45 independently SHA-256-verified Ottawa MATLAB files via HTTP Range without using the earlier cached feature arrays.

## Reproduction comparison

- **10** cross-lab protocol variants × **6** fixed models = **60** model/protocol comparisons.
- **0 differences** in training/test counts, correct classifications, class confusion matrices, per-record prediction lists, or accuracy/macro-F1/balanced-accuracy/healthy-FPR within `1e-10` numerical tolerance.
- Source-only OOD: **6** dataset-direction/feature combinations, **identical** OOD rejection counts and exact numerical threshold/minimum/median/maximum distances (max absolute difference `0.0`).
- Primary results reproduced: hybrid FSTF→Ottawa **10/45**; hybrid Ottawa→FSTF **5/24**; FSTF→Ottawa no-ball load control **10/35**.

**Scope:** This is independent script execution in the same hosted research service, **not** external scientific replication by a separate lab, not a held-out third dataset, and not proof of industrial diagnostic accuracy. The local container's network cannot access Mendeley, so local tests remain offline-only (6/6 passed).