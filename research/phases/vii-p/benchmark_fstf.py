#!/usr/bin/env python3
"""Echo-Load Phase VII-P: exploratory six-class FSTF acoustic benchmark.

One 2-second segment PER ORIGINAL RECORDING is featurized, then evaluated with
leave-speed-group-out folds. No source recording can enter both train and test.
Physical bearing specimens remain shared across speed groups; this is NOT an
unseen-machine benchmark and this is NOT the frozen ELAAF classifier.

Dataset: Ait Ben Ahmed (2023), doi:10.17632/n9y9c7xrz3.1, CC BY 4.0.
"""
import argparse
import csv
import hashlib
import io
import json
import re
import urllib.request
import zipfile
from pathlib import Path

import numpy as np
import scipy.io as sio
import scipy.signal as sig
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

SOURCE = "https://data.mendeley.com/public-api/zip/n9y9c7xrz3/download/1"
DATASET_SHA256 = "6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d"
FS = 44100
CLASSES = ("inner", "outer", "ball", "healthy", "looseness", "combined")
SPEEDS = (600, 1200, 1800)
SENSORS = ("direct", "stethoscope")
ORDERS = np.array([.5, 1, 1.5, 2, 2.5, 3, 3.5, 4, 4.5, 5, 6, 7, 8, 9, 10, 12, 14, 16, 20, 24, 28])
METHODS = ("rms", "fft", "env", "order", "hybrid", "hybrid_bank", "hybrid_refined")


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for part in iter(lambda: f.read(1024 * 1024), b""):
            h.update(part)
    return h.hexdigest()


def download_if_requested(path):
    if path.exists():
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    req = urllib.request.Request(SOURCE, headers={"User-Agent": "Mozilla/5.0", "Referer": "https://data.mendeley.com/"})
    with urllib.request.urlopen(req, timeout=90) as r, open(path, "wb") as f:
        while True:
            chunk = r.read(1024 * 1024)
            if not chunk:
                break
            f.write(chunk)


def metadata(name):
    if not name.lower().endswith(".mat"):
        return None
    if "Datasets 1-" in name:
        sensor = "stethoscope"
    elif "Datasets 2-" in name:
        sensor = "direct"
    else:
        return None
    match = re.search(r"Case ([1-6])", name)
    if not match:
        raise ValueError("Unrecognized label: " + name)
    label = CLASSES[int(match.group(1)) - 1]
    if "First speed" in name:
        speed = 600
    elif "Second speed" in name:
        speed = 1200
    elif "Third speed" in name:
        speed = 1800
    else:
        x = re.findall(r"([0-9]{3,4})rpm", name.replace(" ", ""))
        if not x:
            raise ValueError("Cannot derive speed group: " + name)
        speed = min(SPEEDS, key=lambda a: abs(a - int(x[-1])))
    # IMPORTANT: use NOMINAL speed category, shared across all classes,
    # rather than the slightly fault-correlated exact RPM from filenames.
    return sensor, label, speed


def logbands(ff, pp, edges):
    p = np.maximum(pp, 1e-20)
    return np.asarray([
        np.log10(np.mean(p[(ff >= left) & (ff < right)]) + 1e-20)
        if np.any((ff >= left) & (ff < right)) else -20.
        for left, right in zip(edges[:-1], edges[1:])
    ])


def orderstats(ff, power, fr):
    values = []
    for order in ORDERS:
        target = order * fr
        width = max(.9, .06 * target)
        mask = np.abs(ff - target) <= width
        values.append(np.log10(np.max(power[mask]) + 1e-20) if mask.any() else -20.)
    return np.asarray(values)


def extract(signal, rpm):
    x = np.asarray(signal, dtype=np.float64)[:2 * FS].copy()
    if len(x) < 2 * FS:
        raise ValueError("Recording shorter than 2 seconds")
    if not np.isfinite(x).all():
        raise ValueError("Non-finite signal samples")
    x -= np.mean(x)
    rms = np.sqrt(np.mean(x * x) + 1e-20)
    xn = x / max(rms, 1e-10)
    ff, ps = sig.welch(xn, FS, nperseg=16384, noverlap=8192)
    fft = logbands(ff, ps, np.geomspace(20, 12000, 29))
    sos = sig.butter(4, [700, 7000], fs=FS, btype="bandpass", output="sos")
    filtered = sig.sosfiltfilt(sos, xn)
    env = np.abs(sig.hilbert(filtered))
    env -= np.mean(env)
    fe, pe = sig.welch(env, FS, nperseg=65536, noverlap=32768)
    envelope = logbands(fe, pe, np.geomspace(4, 600, 19))
    fr = rpm / 60
    order = orderstats(fe, pe, fr)
    bank = np.sort(np.vstack([
        orderstats(fe, pe, fr * q) for q in np.linspace(1 / 1.08, 1 / .92, 9)
    ]), axis=0)[-2:].mean(axis=0)
    freq = np.fft.rfftfreq(len(x), 1 / FS)
    power = np.abs(np.fft.rfft(xn * np.hanning(len(x)))) ** 2
    bins = np.flatnonzero((freq >= fr / 1.08) & (freq <= fr / .92))
    fr_refined = fr if len(bins) == 0 else float(freq[bins[np.argmax(power[bins])]])
    order_refined = orderstats(fe, pe, fr_refined)
    simple = np.array([np.log10(rms + 1e-12)])
    features = {
        "rms": simple, "fft": fft, "env": envelope, "order": order,
        "hybrid": np.r_[fft, envelope, order],
        "hybrid_bank": np.r_[fft, envelope, bank],
        "hybrid_refined": np.r_[fft, envelope, order_refined],
    }
    if not all(np.isfinite(value).all() for value in features.values()):
        raise ValueError("Non-finite feature")
    return features, float(rms)


def load_records(archive):
    rows = []
    with zipfile.ZipFile(archive) as z:
        if z.testzip() is not None:
            raise ValueError("Corrupted ZIP entry")
        for entry in z.infolist():
            info = metadata(entry.filename)
            if info is None:
                continue
            sensor, label, speed = info
            buf = z.read(entry)
            mat = sio.loadmat(io.BytesIO(buf), squeeze_me=True)
            x = mat["x"]
            features, rms = extract(x, speed)
            rows.append({
                "record": entry.filename.split("/")[-1], "full_name": entry.filename,
                "sensor": sensor, "label": label, "speed": speed,
                "full_duration_s": round(len(x) / FS, 3), "rms": rms,
                "source_sha256": hashlib.sha256(buf).hexdigest(), "features": features,
            })
    if len(rows) != 36:
        raise ValueError(f"Expected 36 source recordings; found {len(rows)}")
    identities = [(r["sensor"], r["label"], r["speed"]) for r in rows]
    if len(set(identities)) != 36:
        raise ValueError("Missing or duplicated label/sensor/speed combination")
    return rows


def train_predict(train, test, method):
    assert not set(d["full_name"] for d in train) & set(d["full_name"] for d in test)
    clf = make_pipeline(StandardScaler(), SVC(C=2, gamma="scale", class_weight="balanced"))
    clf.fit(np.stack([d["features"][method] for d in train]),
            [d["label"] for d in train])
    return clf.predict(np.stack([d["features"][method] for d in test]))


def evaluate(rows):
    results = {}
    predictions = []
    for sensor in ("direct", "stethoscope", "pooled"):
        for method in METHODS:
            actual, predicted = [], []
            for held_speed in SPEEDS:
                eligible = [d for d in rows if sensor == "pooled" or d["sensor"] == sensor]
                train = [d for d in eligible if d["speed"] != held_speed]
                test = [d for d in eligible if d["speed"] == held_speed]
                outputs = train_predict(train, test, method)
                for d, guess in zip(test, outputs):
                    actual.append(d["label"])
                    predicted.append(str(guess))
                    predictions.append({
                        "protocol": sensor, "method": method,
                        "speed": held_speed, "sensor": d["sensor"], "record": d["record"],
                        "truth": d["label"], "predicted": str(guess),
                    })
            results.setdefault(sensor, {})[method] = {
                "n": len(actual), "correct": sum(a == b for a, b in zip(actual, predicted)),
                "accuracy": float(accuracy_score(actual, predicted)),
                "balanced_accuracy": float(balanced_accuracy_score(actual, predicted)),
                "macro_f1": float(f1_score(actual, predicted, labels=CLASSES,
                                           average="macro", zero_division=0)),
                "confusion": confusion_matrix(actual, predicted, labels=CLASSES).tolist(),
            }
    for source, target in (("stethoscope", "direct"), ("direct", "stethoscope")):
        for method in ("fft", "env", "hybrid", "hybrid_bank"):
            train = [d for d in rows if d["sensor"] == source]
            test = [d for d in rows if d["sensor"] == target]
            outputs = train_predict(train, test, method)
            actual = [d["label"] for d in test]
            results.setdefault(f"sensor_transfer_{source}_to_{target}", {})[method] = {
                "n": len(actual), "correct": sum(a == b for a, b in zip(actual, outputs)),
                "accuracy": float(accuracy_score(actual, outputs)),
                "macro_f1": float(f1_score(actual, outputs, labels=CLASSES,
                                           average="macro", zero_division=0)),
            }
            for d, guess in zip(test, outputs):
                predictions.append({
                    "protocol": f"sensor_transfer_{source}_to_{target}",
                    "method": method, "speed": d["speed"], "sensor": d["sensor"],
                    "record": d["record"], "truth": d["label"],
                    "predicted": str(guess),
                })
    return results, predictions


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--archive", type=Path, help="Downloaded original FSTF dataset ZIP")
    parser.add_argument("--download", action="store_true", help="Download official 75 MB archive")
    parser.add_argument("--output", type=Path, default=Path("out"))
    args = parser.parse_args()
    archive = args.archive or Path("FSTF-2023-original.zip")
    if args.download:
        download_if_requested(archive)
    if not archive.exists():
        parser.error("Use --archive PATH or --download; no source audio was bundled")
    sha = sha256_file(archive)
    if sha != DATASET_SHA256:
        raise ValueError(f"Unexpected source SHA256: {sha}. Expected {DATASET_SHA256}; inspect source version")
    rows = load_records(archive)
    results, preds = evaluate(rows)
    args.output.mkdir(parents=True, exist_ok=True)
    with open(args.output / "results.json", "w") as f:
        json.dump({"archive_sha256": sha, "protocol": "nominal-speed LO(S)O 2-sec recording level",
                   "labels": CLASSES, "results": results}, f, indent=2)
    with open(args.output / "predictions.csv", "w", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=["protocol", "method", "speed", "sensor", "record", "truth", "predicted"])
        writer.writeheader()
        writer.writerows(preds)
    with open(args.output / "recordings.csv", "w", newline="") as f:
        fields = ["sensor", "label", "speed", "record", "full_duration_s", "rms", "source_sha256"]
        writer = csv.DictWriter(f, fieldnames=fields)
        writer.writeheader()
        writer.writerows([{k: d[k] for k in fields} for d in rows])
    for s in ("direct", "stethoscope", "pooled"):
        print(s, {m: (v["correct"], v["n"], round(v["macro_f1"], 4)) for m, v in results[s].items()})
    print("Files generated:", args.output.resolve())


if __name__ == "__main__":
    main()
