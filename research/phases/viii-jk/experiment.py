"""Replay the fixed VIII-J/K protocol on the original source and KAIST audio.

The published target recordings and the earlier WAV corpus are inputs; neither
is copied into the repository. Run with single-thread BLAS as in the README.
"""
import argparse
import hashlib
import io
import json
import os
from pathlib import Path
import platform
import sys
from zipfile import ZipFile

import numpy as np
import pandas as pd
import scipy
from scipy.io import loadmat, wavfile
from scipy.signal import resample_poly
import sklearn

HERE = Path(__file__).resolve().parent
ONLINE = HERE.parent / "viii-online"
sys.path.insert(0, str(ONLINE))
import benchmark as previous  # noqa: E402 - loads the checksum-locked audit

bench, calibration = previous.bench, previous.calibration
ARCHIVE_SHA = "5dd1371ccec00729498e2d151df13593f6400fdced8895481ff6a8a945a5962f"
MEMBERS = {
    "0Nm_Normal.mat": "2b3ff16a9fb43fa929988484e1e390d31e1da0241c90b0d1279eb8ef29010066",
    "0Nm_BPFI_03.mat": "d5bdb08a3ca0e4d05d670ad3dce2cda22a67beebd6548b7fe332929ae9c30f24",
    "0Nm_BPFI_10.mat": "15f62152a69011ceaec4f518d287b67a5f15d0198be5d65076b38618db5184a7",
    "0Nm_BPFO_03.mat": "30c769bda061f714b01f51e2e8e7d876e4c5d311480335bb9d97876cc6eb106b",
    "0Nm_BPFO_10.mat": "db846869053997bacd23773a8a077251183b2ebae0cc3844d1fde8cfe9f97849",
}
NORMAL = "0Nm_Normal.mat"
FAULTS = tuple(k for k in MEMBERS if k != NORMAL)
TARGET_CAL = tuple(range(0, 38, 2))
LOCAL_FIT = tuple(range(0, 12, 2))
LOCAL_REF = tuple(range(14, 26, 2))
LOCAL_CAL = tuple(range(28, 48, 2))
NORMAL_TEST = tuple(range(50, 60, 2))
FAULT_TEST = (5, 15, 25, 35, 45)
GAIN = 0.1


def digest(x):
    return hashlib.sha256(x).hexdigest()


def window_keys():
    normal = sorted(set(TARGET_CAL + LOCAL_FIT + LOCAL_REF + LOCAL_CAL + NORMAL_TEST))
    return [(NORMAL, x) for x in normal] + [(name, x) for name in FAULTS for x in FAULT_TEST]


def prepare(archive):
    if digest(archive.read_bytes()) != ARCHIVE_SHA:
        raise ValueError("KAIST original archive SHA-256 mismatch")
    data, metadata = {}, {}
    keys = window_keys()
    with ZipFile(archive) as z:
        if set(z.namelist()) != set(MEMBERS):
            raise ValueError("Unexpected acoustic member names")
        for name in MEMBERS:
            raw = z.read(name)
            if digest(raw) != MEMBERS[name]:
                raise ValueError("MAT member SHA-256 mismatch: " + name)
            mat = loadmat(io.BytesIO(raw), squeeze_me=True, struct_as_record=False)
            signal = mat["Signal"]
            audio = np.asarray(signal.y_values.values, dtype=np.float64)
            dt = float(signal.x_values.increment)
            label = str(signal.y_values.quantity.label)
            transform = signal.y_values.quantity.unit_transformation
            if (audio.ndim != 1 or len(audio) < 60 * 51200 or
                not np.isfinite(audio).all() or not np.isclose(dt, 1 / 51200, rtol=0, atol=1e-12) or
                label != "Pa" or float(transform.offset) != 0 or float(transform.factor) != 1):
                raise ValueError("Unexpected source format or unit: " + name)
            metadata[name] = dict(sha256=MEMBERS[name], samples=int(len(audio)),
                                  interval_seconds=dt, units=label)
            for _, start in [k for k in keys if k[0] == name]:
                segment = audio[start * 51200:(start + 2) * 51200]
                resampled = resample_poly(segment * GAIN, 5, 16)
                if len(resampled) != 32000 or not np.isfinite(resampled).all():
                    raise ValueError("Unexpected resampling result")
                clipped = int(np.count_nonzero((resampled < -1) | (resampled > 32767 / 32768)))
                pcm = np.rint(np.clip(resampled, -1, 32767 / 32768) * 32768).astype(np.int16)
                padded = np.zeros(160000, dtype=np.int16)
                padded[64000:96000] = pcm
                buf = io.BytesIO()
                wavfile.write(buf, 16000, padded)
                data[(name, start)] = dict(file=name, start_seconds=start,
                    sha256=MEMBERS[name], truth=int(name != NORMAL),
                    clipped_samples=clipped, feature=bench.extract(buf.getvalue()))
    if len(data) != 49:
        raise ValueError("Unexpected target window count")
    return data, metadata


def get(data, name, starts):
    return [data[(name, s)] for s in starts]


def score_summary(rows, scores, threshold):
    if len(rows) != len(scores) or not np.isfinite(scores).all():
        raise ValueError("Invalid predictions")
    pred = np.asarray(scores) > threshold
    truth = np.asarray([r["truth"] for r in rows])
    m = previous.metrics(truth, pred, scores)
    by_file = {}
    for name in FAULTS:
        mask = np.asarray([r["file"] in (NORMAL, name) for r in rows])
        sub = truth[mask]
        by_file[name] = dict(hits=int(pred[mask][sub == 1].sum()),
                             count=int((sub == 1).sum()),
                             auc=float(sklearn.metrics.roc_auc_score(sub, np.asarray(scores)[mask])))
    m["macro_fault_file_auc"] = float(np.mean([x["auc"] for x in by_file.values()]))
    predictions = []
    for r, score, alarm in zip(rows, scores, pred):
        item = {k: v for k, v in r.items() if k != "feature"}
        item.update(score=float(score), alarm=bool(alarm))
        predictions.append(item)
    return dict(threshold=float(threshold), metrics=m, by_fault_file=by_file,
                predictions=predictions)


def simulate(seed=910240, n=20000):
    rng = np.random.default_rng(seed)
    independent = rng.normal(size=(n, 20))
    iid_alarm = independent[:, -1] > np.max(independent[:, :19], axis=1)
    innovations = rng.normal(size=(n, 20))
    ar = np.empty_like(innovations)
    ar[:, 0] = innovations[:, 0]
    for t in range(1, 20):
        ar[:, t] = .9 * ar[:, t-1] + np.sqrt(1-.9**2) * innovations[:, t]
    ar_alarm = ar[:, -1] > np.max(ar[:, :19], axis=1)
    shifted = rng.normal(size=(n, 20))
    shifted[:, -1] += .75
    shift_alarm = shifted[:, -1] > np.max(shifted[:, :19], axis=1)
    return {"seed": seed, "trials_each": n, "calibration_count": 19,
            "threshold": "calibration maximum; strict greater-than", "ar1_rho": .9,
            "shift": .75, "cases": {
                name: {"alarms": int(v.sum()), "rate": float(v.mean())}
                for name, v in (("iid_normal", iid_alarm), ("ar1_normal", ar_alarm),
                                ("shifted_test", shift_alarm))}}


def replay_source(items, old, values, raw, family, prior):
    test = items[48:]
    order = [r["sha256"] for r in test]
    old_el = old[old.method == "ELAAF"].set_index("sha").loc[order]
    np.testing.assert_allclose(values["frozen"][24:40], old_el.score.to_numpy(), rtol=1e-10, atol=1e-10)
    threshold = calibration.conformal_cutoff(values["frozen"][12:24], .1)
    np.testing.assert_array_equal(values["frozen"][24:40] > threshold, old_el.alarm.to_numpy())
    for j, name in enumerate(("H_raw", "E_raw")):
        original = old[old.method == name].set_index("sha").loc[order]
        np.testing.assert_allclose(raw[24:40, j], original.score.to_numpy(), rtol=1e-10, atol=1e-10)
    for method, score in values.items():
        p = prior["rates"]["nominal"][family]["methods"][method]
        np.testing.assert_allclose(score[24:40], [r["score"] for r in p["predictions"][:16]],
                                   rtol=1e-10, atol=1e-10)
        np.testing.assert_allclose(calibration.conformal_cutoff(score[12:24], .1), p["threshold"],
                                   rtol=1e-10, atol=1e-10)


def evaluate(source_data, data):
    tests = get(data, NORMAL, NORMAL_TEST) + [r for name in FAULTS for r in get(data, name, FAULT_TEST)]
    target_cal = get(data, NORMAL, TARGET_CAL)
    prior = json.loads((ONLINE / "results.json").read_text())
    source_results = {}
    for family, (items, old) in source_data.items():
        values, raw, ae = previous.model_scores(items, target_cal + tests)
        replay_source(items, old, values, raw, family, prior)
        methods = {}
        for method, score in values.items():
            source_threshold = calibration.conformal_cutoff(score[12:24], .1)
            target_threshold = calibration.conformal_cutoff(score[40:59], .05)
            if not np.isinf(calibration.conformal_cutoff(score[12:24], .05)):
                raise ValueError("Source 5% cutoff must be infinite at n=12")
            if not np.isfinite(target_threshold):
                raise ValueError("Target 5% cutoff should be finite at n=19")
            methods[method] = dict(
                source_only=score_summary(tests, score[59:84], source_threshold),
                target_calibrated=score_summary(tests, score[59:84], target_threshold),
                target_calibration_scores=[float(x) for x in score[40:59]],
                source_calibration_count=12, source_alpha=.1,
                target_calibration_count=19, target_alpha=.05)
        source_results[family] = dict(source_replayed=True, autoencoder=ae, methods=methods)
    local = get(data, NORMAL, LOCAL_FIT + LOCAL_REF + LOCAL_CAL) + tests
    v = np.stack([r["feature"][0] for r in local])
    spectrum = np.stack([r["feature"][2] for r in local])
    raw = np.column_stack((bench.knn(v[:, :5], 6), bench.knn(v[:, 5:], 6)))
    ref = raw[:6]
    scores = {name: np.column_stack([fn(ref[:, j], raw[:, j]) for j in (0, 1)]).max(axis=1)
              for name, fn in (("frozen", calibration.frozen),
                               ("extended_rank", calibration.extended_rank),
                               ("robust_log", calibration.robust_log))}
    scores["fft_knn"] = bench.knn(spectrum, 6)
    local_results = {}
    for method, score in scores.items():
        threshold = calibration.conformal_cutoff(score[6:16], .1)
        local_results[method] = score_summary(tests, score[16:41], threshold)
        local_results[method]["calibration_scores"] = [float(x) for x in score[6:16]]
    return source_results, local_results


def main(args):
    if os.environ.get("FULL") == "1":
        raise ValueError("FULL=1 changes the frozen feature extractor; unset it")
    data, metadata = prepare(args.target)
    sources = previous.source(args.corpus)
    source, local = evaluate(sources, data)
    body = {"phase": "VIII-J/K", "protocol": "PREREGISTRATION.md",
        "archive_sha256": ARCHIVE_SHA, "members": metadata, "pcm_gain": GAIN,
        "selected_unique_windows": len(data),
        "total_clipped_samples": sum(r["clipped_samples"] for r in data.values()),
        "total_resampled_samples": len(data)*32000,
        "environment": {"python": platform.python_version(), "numpy": np.__version__,
                        "scipy": scipy.__version__, "pandas": pd.__version__,
                        "sklearn": sklearn.__version__},
        "source": source, "local": local, "scalar_simulation": simulate()}
    args.out.write_text(json.dumps(body, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--out", type=Path, default=HERE / "results.json")
    main(p.parse_args())
