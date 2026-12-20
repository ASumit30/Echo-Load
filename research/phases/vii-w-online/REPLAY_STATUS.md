# Phase VII-W/Online — reproducibility verification (COMPLETED)

**Date:** 21 December 2026 · **Verified program:** `run_ahu.py` SHA-256 `2a4c58e156f1d706eae7539bd4c4369ed5df8923cd08c22b1275104691a4c036`.

- Original research: 60 AHU MATLAB files SHA-256 verified, 30 DM plus 30 paired PM, finite 500,000-sample 20 kHz `Datas` vectors, one SHA-256 per original file.
- FSTF source ZIP: pinned SHA-256 `6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d` verified. Source used 24 shared-class original recordings.
- Ottawa: 45 shared-class recordings verified against individual official SHA-256 values.
- **Independent fresh CLI replay #1:** published `run_ahu.py --mode lobo` downloaded 30 direct microphone originals, exited 0, reproduced all 27 predictions in both methods, identical 3×3 confusion matrices (19/27 hybrid, 22/27 normalized envelope).
- **Independent fresh CLI replay #2:** published `run_ahu.py --mode all` completed, exited 0, reproduced all previous LOBO results and **all four external configurations** (DM hybrid 8/30, DM envelope 4/30, PM hybrid 9/30, PM envelope 6/30), with identical 4×4 confusion matrices and every per-record prediction.
- Both frozen 69-record source-training feature hashes matched Phase VII-U's original.
- GitHub-published source files passed all 11 per-file SHA256 manifest checks. Offline regression tests passed **21/21**.
- **MCAD remains unvalidated:** 225 official `.bkc` files catalogued (~53.09 billion bytes); original byte-range access returned HTTP 403, and the MATLAB decoder has not been verified against this source. Do not claim MCAD signal acquisition or benchmark scores.

A successful reproduction verifies the experiments **within the supplied dataset and protocol**, not diagnosis of new machines. Cross-laboratory performance is still poor and no production release is permitted.
