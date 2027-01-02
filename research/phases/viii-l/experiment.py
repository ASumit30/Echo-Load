"""Reproduce source-fold scores, then evaluate on 20 grouped Ottawa bearings."""
import argparse
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import platform
import sys

import numpy as np
import pandas as pd
import scipy
from scipy.io import loadmat, wavfile
from scipy.signal import resample_poly
import sklearn
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


acquire = load_module("echo_viii_l_acquire", HERE / "acquire.py")
jk = load_module("echo_viii_jk_experiment", HERE.parent / "viii-jk/experiment.py")

previous = jk.previous
calibration = jk.calibration
GAINS = {"1.0": 1.0, "0.1": .1}


def family_for(bearing_id):
    if not 1 <= bearing_id <= 20:
        raise ValueError("invalid bearing ID")
    return "I" if bearing_id <= 5 else "O" if bearing_id <= 10 else "B" if bearing_id <= 15 else "C"


def identities():
    for bearing_id in range(1, 21):
        family = family_for(bearing_id)
        for stage in (0, 1, 2):
            name = f"{'H' if stage == 0 else family}_{bearing_id}_{stage}.mat"
            yield bearing_id, family, stage, name


def extract(data_dir, center=False):
    expected = acquire.registry_hashes()
    records = []
    targets = {gain: [] for gain in GAINS}
    clipping = {gain: [] for gain in GAINS}
    for bearing, family, stage, name in identities():
        raw = (data_dir / name).read_bytes()
        h = hashlib.sha256(raw).hexdigest()
        if h != expected[name]:
            raise ValueError("Source MAT checksum mismatch: " + name)
        mat = loadmat(io.BytesIO(raw), squeeze_me=True)
        x = mat.get(name[:-4])
        if x is None or x.shape != (420000, 5) or not np.isfinite(x[:, 1]).all():
            raise ValueError("Unexpected or nonfinite microphone channel: " + name)
        rec = dict(file=name, sha256=h, bearing=bearing, family=family, stage=stage,
                   truth=int(stage > 0), rpm=float(x[0, 2]), load_n=float(x[0, 3]))
        records.append(rec)
        segment = np.asarray(x[4*42000:6*42000, 1], dtype=float)
        if center:
            segment = segment - np.mean(segment)
        for label, gain in GAINS.items():
            signal = resample_poly(segment * gain, 8, 21)
            if len(signal) != 32000 or not np.isfinite(signal).all():
                raise ValueError("Unexpected resampled shape: " + name)
            clip_count = int(np.count_nonzero((signal < -1) | (signal > 32767/32768)))
            clipping[label].append(clip_count)
            pcm = np.rint(np.clip(signal, -1, 32767/32768)*32768).astype(np.int16)
            padded = np.zeros(160000, dtype=np.int16)
            padded[64000:96000] = pcm
            out = io.BytesIO()
            wavfile.write(out, 16000, padded)
            targets[label].append(dict(feature=jk.bench.extract(out.getvalue())))
    if len(records) != 60 or len({r["sha256"] for r in records}) != 60:
        raise ValueError("Unexpected record or hash count")
    return records, targets, clipping


def grouped_thresholds(records, scores):
    """Return thresholds and alarms with the entire test bearing excluded."""
    scores = np.asarray(scores, dtype=float)
    if len(records) != len(scores):
        raise ValueError("Record and score counts differ")
    thresholds = {}
    alarms = np.zeros(len(records), dtype=bool)
    calibration_ids = {}
    for test_parity in (0, 1):
        label = "even_test" if test_parity == 0 else "odd_test"
        calidx = [j for j, r in enumerate(records)
                  if r["stage"] == 0 and r["bearing"] % 2 != test_parity]
        testidx = [j for j, r in enumerate(records) if r["bearing"] % 2 == test_parity]
        cal_ids = [records[j]["bearing"] for j in calidx]
        test_ids = {records[j]["bearing"] for j in testidx}
        if len(calidx) != 10 or len(testidx) != 30 or set(cal_ids) & test_ids:
            raise ValueError("Invalid specimen-disjoint target split")
        threshold = calibration.conformal_cutoff(scores[calidx], .1)
        thresholds[label] = float(threshold)
        calibration_ids[label] = cal_ids
        alarms[testidx] = scores[testidx] > threshold
    return thresholds, calibration_ids, alarms


def summarize(records, scores, alarms, allowed_ids):
    idx = [j for j, r in enumerate(records) if r["bearing"] in allowed_ids]
    rows = [records[j] for j in idx]
    values = np.asarray(scores)[idx]
    flags = np.asarray(alarms, dtype=bool)[idx]
    y = np.asarray([r["truth"] for r in rows])
    result = dict(healthy=int((y == 0).sum()), fault=int((y == 1).sum()),
                  false_alarms=int(flags[y == 0].sum()), hits=int(flags[y == 1].sum()),
                  auc=float(roc_auc_score(y, values)),
                  pauc=float(roc_auc_score(y, values, max_fpr=.1)),
                  score_levels=int(len(np.unique(values))),
                  stages={}, families={}, bearing_any=0, bearing_both=0,
                  paired_ranking={"greater":0, "equal":0, "less":0})
    for stage in (1, 2):
        keep = np.asarray([r["stage"] == stage for r in rows])
        result["stages"][str(stage)] = dict(hits=int(flags[keep].sum()), count=int(keep.sum()))
    for family in ("I", "O", "B", "C"):
        keep = np.asarray([r["family"] == family and r["stage"] > 0 for r in rows])
        if keep.any():
            result["families"][family] = dict(hits=int(flags[keep].sum()), count=int(keep.sum()))
    for bearing in sorted(allowed_ids):
        indices = [j for j, r in enumerate(records) if r["bearing"] == bearing]
        if len(indices) != 3:
            raise ValueError("Each bearing must have exactly three recordings")
        ordered = sorted(indices, key=lambda j: records[j]["stage"])
        if [records[j]["stage"] for j in ordered] != [0, 1, 2]:
            raise ValueError("Stages incomplete")
        actual_flags = [bool(alarms[j]) for j in ordered[1:]]
        result["bearing_any"] += int(any(actual_flags))
        result["bearing_both"] += int(all(actual_flags))
        for j in ordered[1:]:
            category = "greater" if scores[j] > scores[ordered[0]] else "less" if scores[j] < scores[ordered[0]] else "equal"
            result["paired_ranking"][category] += 1
    return result


def evaluate(sources, records, targets):
    prior = json.loads((HERE.parent / "viii-online/results.json").read_text())
    all_targets = targets["1.0"] + targets["0.1"]
    output = {}
    all_ids = set(range(1, 21))
    matched_ids = all_ids - set(range(11, 16))
    for family, (items, old) in sources.items():
        values, raw, ae = previous.model_scores(items, all_targets)
        jk.replay_source(items, old, values, raw, family, prior)
        result = dict(source_replayed=True, autoencoder=ae, gains={})
        for gain_index, gain in enumerate(GAINS):
            methods = {}
            for method, v in values.items():
                scores = v[40+60*gain_index:40+60*(gain_index+1)]
                if len(scores) != 60 or not np.isfinite(scores).all():
                    raise ValueError("Invalid target scores")
                source_threshold = calibration.conformal_cutoff(v[12:24], .1)
                if not np.isinf(calibration.conformal_cutoff(v[12:24], .05)):
                    raise ValueError("Expected infinite source threshold at alpha .05")
                target_thresholds, cal_ids, target_alarms = grouped_thresholds(records, scores)
                source_alarms = scores > source_threshold
                entry = {"scores": [float(x) for x in scores],
                         "source_only": {"threshold":float(source_threshold),
                            "alarms":[bool(x) for x in source_alarms],
                            "all":summarize(records, scores, source_alarms, all_ids),
                            "without_ball":summarize(records, scores, source_alarms, matched_ids)},
                         "target_calibrated": {"thresholds":target_thresholds,
                            "calibration_bearing_ids":cal_ids,
                            "alarms":[bool(x) for x in target_alarms],
                            "all":summarize(records, scores, target_alarms, all_ids),
                            "without_ball":summarize(records, scores, target_alarms, matched_ids)}}
                methods[method] = entry
            result["gains"][gain] = methods
        output[family] = result
    return output


def main(args):
    if os.environ.get("FULL") == "1":
        raise ValueError("Unset FULL to preserve the frozen two-second extractor")
    records, targets, clipping = extract(args.target, center=args.center)
    sources = previous.source(args.corpus)
    results = evaluate(sources, records, targets)
    data = {"phase":"VIII-L", "protocol":"PREREGISTRATION.md",
            "target_doi":"10.17632/y2px5tg92h.5", "sample_rate_hz":42000,
            "segment_start_seconds":4, "segment_duration_seconds":2,
            "records":records, "gain_clipped_samples":clipping,
            "total_samples_per_gain":60*32000, "results":results,
            "environment":{"python":platform.python_version(), "numpy":np.__version__,
                "scipy":scipy.__version__, "pandas":pd.__version__, "sklearn":sklearn.__version__}}
    if args.center:
        data["posthoc_preprocessing"] = "subtract each target window mean before resampling"
        data["posthoc_plan"] = "POSTHOC_PLAN.md"
    out = args.out or HERE / ("centered_results.json" if args.center else "results.json")
    out.write_text(json.dumps(data, sort_keys=True, separators=(",", ":")) + "\n")


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target", type=Path, required=True)
    p.add_argument("--corpus", type=Path, required=True)
    p.add_argument("--center", action="store_true", help="post-hoc target mean-subtraction diagnostic")
    p.add_argument("--out", type=Path)
    main(p.parse_args())
