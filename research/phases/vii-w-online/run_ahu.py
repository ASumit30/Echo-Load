#!/usr/bin/env python3
"""Echo-Load Phase VII-W/Online: AHU original-recording reproducible research.

Downloads only publicly shared AHU raw files; validates their SHA-256 against
measured reference manifests; never uploads / publishes original audio.

The ONLY independent unit in the 3-class AHU LOBO experiment is the physical
bearing specimen (nine defective specimens). Speed recordings are repeats.
"""
from __future__ import annotations

import argparse
import hashlib
import importlib.util
import json
import re
from pathlib import Path
from urllib.request import urlopen

import numpy as np
from scipy import io as sio, signal as ss
from sklearn.metrics import confusion_matrix, f1_score, balanced_accuracy_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

GOOGLE_FOLDER = "1Ul3F-i-szqncYjdr7SBZS-g7-fdw6eT0"
SOURCE_RUNNER_URL = ("https://raw.githubusercontent.com/ASumit30/Echo-Load/"
                     "research/phase-vii/research/phases/vii-s/run_cross_lab.py")
SOURCE_SHA256 = "d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a"
REFERENCE_URL = ("https://raw.githubusercontent.com/ASumit30/Echo-Load/"
                 "13ec19caefe33f33c40f424e74e6a6db3121d87c/research/phases/"
                 "vii-w-online/results_measured.json")
REFERENCE_SHA256 = "9e69f585e8b11b97d405c124ef5591aeb8ef2256811229a76776c0fa19acd4f8"
SOURCE_TRAIN_HASHES = {
    "frozen_hybrid": "87abbdcfffaab1d87c95827e63b5d6cd74a9869a0c7309f662a54ba58327661b",
    "envelope_shape": "7db05bdf5efb90bc6d1b9f53f0fdc05991139c3e0f87461deb5cd5f8c05d8428",
}
CLASSES4 = ["healthy", "inner", "outer", "ball"]
CLASSES3 = ["ball", "inner", "outer"]
SAMPLE_RATE = 16000
FFT_EDGES = np.geomspace(20, 7500, 29)
ENV_EDGES = np.geomspace(4, 600, 19)
FILTER = ss.butter(4, [700, 6500], btype="bandpass", fs=SAMPLE_RATE, output="sos")


def sha256(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def parse_ahu_path(path: str) -> dict:
    """Do not infer labels from waveforms. Require consistent official path/name."""
    parts = path.replace("\\", "/").split("/")
    if len(parts) not in (4, 5) or parts[:1] != ["Raw data"] or parts[1] not in ("DM", "PM"):
        raise ValueError(f"Unexpected AHU path: {path}")
    name = parts[-1]
    match = re.fullmatch(r"(DM|PM)_L05_r(600|900|1200)_(N|B0[123]|IR0[123]|OR0[123])\.mat", name)
    if not match or parts[1] != match.group(1):
        raise ValueError(f"Unexpected AHU filename: {path}")
    mode, rpm_text, code = match.groups()
    if code == "N":
        if parts[2] != "Healthy" or len(parts) != 4:
            raise ValueError("Healthy filename/folder conflict")
        label, specimen, mechanism = "healthy", "healthy_ref", "healthy"
    else:
        if len(parts) != 5:
            raise ValueError("Missing damage-mechanism folder")
        label = "ball" if code.startswith("B") else "inner" if code.startswith("IR") else "outer"
        specimen = code
        mechanism = {"01": "pitting", "02": "crack", "03": "wear"}[code[-2:]]
        folder = {"ball": "ball", "inner": "inner ring", "outer": "outer ring"}[label]
        if parts[2:4] != [folder, mechanism]:
            raise ValueError("Path contradicts code's fault location/mechanism")
    return {"path": path, "filename": name, "mode": mode, "rpm": int(rpm_text),
            "specimen": specimen, "mechanism": mechanism, "label": label}


def logbands(freq: np.ndarray, power: np.ndarray, edges: np.ndarray) -> np.ndarray:
    return np.array([
        np.log10(np.mean(power[(freq >= a) & (freq < b)]) + 1e-20)
        if np.any((freq >= a) & (freq < b)) else -20.0
        for a, b in zip(edges[:-1], edges[1:])
    ], dtype=np.float64)


def features_from_signal(signal: np.ndarray, fs: int) -> dict:
    """Exact original frozen VII-S features, with only 20k->16kHz resampling added."""
    signal = np.asarray(signal, dtype=np.float64)
    if fs != 20000 or len(signal) != 500000 or not np.isfinite(signal).all():
        raise ValueError("Expected 500000 finite samples at 20000 Hz")
    x = ss.resample_poly(signal[:40000], 4, 5)
    assert x.shape == (32000,)
    x = x - x.mean()
    rms = np.sqrt(np.mean(x*x) + 1e-20)
    y = x / max(rms, 1e-10)
    f, p = ss.welch(y, fs=16000, nperseg=4096, noverlap=2048)
    fft = logbands(f, p, FFT_EDGES)
    env = np.abs(ss.hilbert(ss.sosfiltfilt(FILTER, y)))
    env = env - env.mean()
    fe, pe = ss.welch(env, fs=16000, nperseg=16384, noverlap=8192)
    ev = logbands(fe, pe, ENV_EDGES)
    assert np.isfinite(fft).all() and np.isfinite(ev).all()
    return {"fft": fft, "envelope": ev, "hybrid": np.r_[fft, ev]}


def feature_vector(f: dict, method: str) -> np.ndarray:
    if method == "frozen_hybrid":
        return np.asarray(f["hybrid"], dtype=np.float64)
    if method == "envelope_shape":
        e = np.asarray(f["envelope"], dtype=np.float64)
        return (e-e.mean())/(e.std()+1e-6)
    raise ValueError(method)


def read_mat(path: Path, expected_sha: str | None = None) -> tuple[dict, str]:
    data = path.read_bytes()
    actual = sha256(data)
    if expected_sha and actual != expected_sha:
        raise ValueError(f"SHA mismatch: {path}: expected={expected_sha} actual={actual}")
    if not data.startswith(b"MATLAB 5.0 MAT-file"):
        raise ValueError("Not a supported MATLAB v5 file")
    obj = sio.loadmat(path, squeeze_me=True)
    if "Datas" not in obj or "fs" not in obj:
        raise ValueError("Missing Datas/fs variables")
    freq = np.asarray(obj["fs"]).item()
    audio = np.asarray(obj["Datas"], dtype=np.float64).ravel()
    return features_from_signal(audio, int(freq)), actual


def specimen_splits(rows: list[dict]):
    """Yields strictly specimen-grouped folds. Healthy excluded by caller."""
    ids = sorted({r["specimen"] for r in rows})
    for test_id in ids:
        train = [r for r in rows if r["specimen"] != test_id]
        test = [r for r in rows if r["specimen"] == test_id]
        if not train or not test or {x["specimen"] for x in train} & {x["specimen"] for x in test}:
            raise ValueError("Specimen leakage")
        yield train, test


def classifier(X: np.ndarray, y: list[str]):
    pipe = make_pipeline(StandardScaler(), SVC(C=2, gamma="scale", class_weight="balanced"))
    pipe.fit(X, y)
    return pipe


def measure(y: list[str], yp: list[str], classes: list[str]) -> dict:
    return {"n": len(y), "correct": int(sum(a == b for a, b in zip(y, yp))),
            "accuracy": float(np.mean(np.array(y) == np.array(yp))),
            "macro_f1": float(f1_score(y, yp, labels=classes, average="macro", zero_division=0)),
            "balanced_accuracy": float(balanced_accuracy_score(y, yp)),
            "classes": classes, "confusion": confusion_matrix(y, yp, labels=classes).tolist()}


def eval_lobo(rows: list[dict]) -> dict:
    faults = [r for r in rows if r["label"] in CLASSES3]
    if len(faults) != 27 or len({r["specimen"] for r in faults}) != 9:
        raise ValueError("Expected 27 recordings and 9 defective specimens")
    output = {}
    for method in SOURCE_TRAIN_HASHES:
        preds = []
        for tr, te in specimen_splits(faults):
            model = classifier(np.stack([feature_vector(r["features"], method) for r in tr]),
                               [r["label"] for r in tr])
            predicted = model.predict(np.stack([feature_vector(r["features"], method) for r in te]))
            preds.extend({"filename": r["filename"], "specimen": r["specimen"], "rpm": r["rpm"],
                          "mechanism": r["mechanism"], "truth": r["label"], "pred": str(p)}
                         for r, p in zip(te, predicted))
        out = measure([p["truth"] for p in preds], [p["pred"] for p in preds], CLASSES3)
        out["predictions"] = preds
        output[method] = out
    return output


def load_pinned_source(path: Path):
    if not path.exists():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(urlopen(SOURCE_RUNNER_URL, timeout=60).read())
    if sha256(path.read_bytes()) != SOURCE_SHA256:
        raise ValueError("Frozen VII-S source SHA mismatch; abort")
    spec = importlib.util.spec_from_file_location("frozen_vii_s_for_ahu", path)
    mod = importlib.util.module_from_spec(spec)
    import sys
    sys.modules[spec.name] = mod
    spec.loader.exec_module(mod)
    return mod


def eval_external(rows: list[dict], base, fstf_zip: Path | None = None) -> tuple[dict, dict]:
    session = base.request_session()
    fstf = base.load_fstf(session, fstf_zip)
    # Mendeley may issue time-limited S3 redirects. Supply the signed URL
    # to the upstream random-access ZIP loader while keeping SHA verification.
    response = session.get(base.OTTAWA_URL, timeout=60, stream=True)
    response.raise_for_status()
    signed_url = response.url
    response.close()
    previous_url = base.OTTAWA_URL
    base.OTTAWA_URL = signed_url
    try:
        ottawa = base.load_ottawa(session)
    finally:
        base.OTTAWA_URL = previous_url
    src = fstf + ottawa
    if len(fstf) != 24 or len(ottawa) != 45 or len(src) != 69:
        raise ValueError("Pinned source training set incomplete")
    training_hashes = {};out = {"DM": {}, "PM": {}}
    for method in SOURCE_TRAIN_HASHES:
        X = np.stack([feature_vector(r["features"], method) for r in src])
        training_hashes[method] = sha256(np.ascontiguousarray(X, dtype='<f8').tobytes())
        if training_hashes[method] != SOURCE_TRAIN_HASHES[method]:
            raise ValueError("Source feature order/content changed; abort")
        model = classifier(X, [r["label"] for r in src])
        for mode in ("DM", "PM"):
            subset = [r for r in rows if r["mode"] == mode]
            if len(subset) != 30:
                raise ValueError(f"Expected 30 {mode} AHU recordings")
            predicted = model.predict(np.stack([feature_vector(r["features"], method) for r in subset]))
            yp = [str(v) for v in predicted]
            y = [r["label"] for r in subset]
            res = measure(y, yp, CLASSES4)
            res["healthy_fp"] = int(sum(a == "healthy" and b != "healthy" for a, b in zip(y, yp)))
            res["predictions"] = [{"filename": r["filename"], "specimen": r["specimen"],
                                   "rpm": r["rpm"], "truth": a, "pred": b}
                                  for r, a, b in zip(subset, y, yp)]
            out[mode][method] = res
    return out, training_hashes


def list_and_download(cache: Path, modes: tuple[str, ...], expected: dict) -> list[dict]:
    try:
        import gdown
    except ImportError as e:
        raise RuntimeError('gdown required: pip install -r requirements.txt') from e
    info = gdown.download_folder(id=GOOGLE_FOLDER, quiet=True, skip_download=True)
    if info is None:
        raise RuntimeError("Public Drive folder unavailable")
    rows = []
    for item in info:
        if not item.path.endswith(".mat"):
            continue
        parsed = parse_ahu_path(item.path)
        if parsed["mode"] not in modes:
            continue
        exp = expected.get(parsed["mode"], {}).get(parsed["filename"])
        if not exp:
            raise ValueError("File not present in frozen original SHA manifest: " + parsed["filename"])
        path = cache / parsed["mode"] / parsed["filename"]
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            if not gdown.download(id=item.id, output=str(path), quiet=True):
                raise RuntimeError("Could not download " + parsed["filename"])
        feats, actual = read_mat(path, exp)
        rows.append({**parsed, "sha256": actual, "drive_id": item.id, "features": feats})
    expected_count = 30 * len(modes)
    if len(rows) != expected_count:
        raise ValueError(f"Expected {expected_count} verified AHU files; got {len(rows)}")
    return rows


def main():
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--mode", choices=("lobo", "external", "all"), default="lobo")
    ap.add_argument("--reference", default=REFERENCE_URL,
                    help="Frozen reference JSON path or immutable GitHub URL")
    ap.add_argument("--cache", type=Path, default=Path("private_ahu_cache"))
    ap.add_argument("--source-script", type=Path, default=Path("frozen_vii_s/run_cross_lab.py"))
    ap.add_argument("--fstf-zip", type=Path, default=None)
    ap.add_argument("--out", type=Path, default=Path("new_ahu_results.json"))
    args = ap.parse_args()
    if str(args.reference).startswith("https://"):
        reference = json.loads(urlopen(str(args.reference), timeout=60).read())
    else:
        reference = json.loads(Path(args.reference).read_text())
    serialized = json.dumps(reference, sort_keys=True, separators=(",", ":")).encode()
    if sha256(serialized) != REFERENCE_SHA256:
        raise ValueError("Frozen research manifest changed; abort instead of silently updating")
    expected = {mode: {r["filename"]: r["sha256"] for r in reference["ahu"][f"manifest_{mode.lower()}"]}
                for mode in ("DM", "PM")}
    modes = ("DM", "PM") if args.mode in ("external", "all") else ("DM",)
    rows = list_and_download(args.cache, modes, expected)
    out = {"status": "research_only", "independent_unit": "physical_bearing_specimen",
           "raw_files_verified": len(rows), "reproduces_frozen_reference": None}
    if args.mode in ("lobo", "all"):
        out["lobo"] = eval_lobo([r for r in rows if r["mode"] == "DM"])
    if args.mode in ("external", "all"):
        base = load_pinned_source(args.source_script)
        ext, hashes = eval_external(rows, base, args.fstf_zip)
        out["external_dm"] = ext["DM"]
        out["external_pm"] = ext["PM"]
        out["training_feature_sha256"] = hashes
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(out, indent=2) + "\n")
    print(json.dumps({k: {m: (v.get('correct'),v.get('n')) for m,v in val.items()}
                      for k,val in out.items() if k in ('lobo','external_dm','external_pm')}, indent=2))
    print('Research results saved:', args.out)


if __name__ == "__main__":
    main()
