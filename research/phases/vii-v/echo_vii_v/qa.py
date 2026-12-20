"""Validate source data integrity and acquisition metadata, not fault correctness.

Audit rules are intentionally conservative. A JSON flag saying a specimen was
verified is not itself physical ground truth; an independent human must inspect
its evidence. Any synthetic fixture is blocked from use as field data.
"""
from __future__ import annotations
import argparse
from collections import Counter, defaultdict
from datetime import datetime
import hashlib
import json
from pathlib import Path
import sys
from typing import Any

import numpy as np
from scipy.io import wavfile

LABELS = {"healthy", "inner_race", "outer_race", "rolling_element"}
CHANNELS = ["microphone", "accelerometer", "tachometer"]
EXPECTED_RATE = 48000
MIN_SECONDS = 10.0


def sha256_file(path: Path) -> str:
    sha = hashlib.sha256()
    with path.open("rb") as fd:
        for block in iter(lambda: fd.read(1024 * 1024), b""):
            sha.update(block)
    return sha.hexdigest()


def safe_path(root: Path, relative: str) -> Path:
    """Resolve a data path and reject absolute, traversal and symlink escapes."""
    if not isinstance(relative, str) or not relative:
        raise ValueError("File path must be a nonempty relative string")
    candidate = Path(relative)
    if candidate.is_absolute() or ".." in candidate.parts:
        raise ValueError(f"Unsafe relative path: {relative!r}")
    resolved_root = root.resolve()
    target = (resolved_root / candidate).resolve()
    if not target.is_relative_to(resolved_root):
        raise ValueError(f"Path escapes dataset root: {relative!r}")
    return target


def normalized_wave(audio: np.ndarray) -> np.ndarray:
    if audio.dtype == np.int16:
        return audio.astype(np.float64) / 32768.0
    if audio.dtype == np.int32:
        return audio.astype(np.float64) / 2147483648.0
    if audio.dtype == np.uint8:
        return (audio.astype(np.float64) - 128) / 128.0
    if audio.dtype.kind == "f":
        return audio.astype(np.float64)
    raise ValueError(f"Unsupported WAV sample encoding: {audio.dtype}")


def estimate_tach_rpm(tach: np.ndarray, fs: int, pulses_per_rev: int) -> dict:
    """Estimate RPM from monotonic rising crossings on a conditioned pulse channel.

    Low-amplitude unconditioned/noisy signals can create false edges; use only
    after instrumentation review. Tach quality does not validate shaft identity.
    """
    x = np.asarray(tach, dtype=float)
    if pulses_per_rev < 1 or pulses_per_rev > 128:
        raise ValueError("pulses_per_rev must be between 1 and 128")
    if not np.isfinite(x).all() or x.size < fs:
        raise ValueError("Tach signal short or nonfinite")
    low, high = np.percentile(x, [10, 99.9])
    if high - low < 0.08:
        raise ValueError("Tach channel has insufficient pulse amplitude")
    threshold = (high + low) / 2
    indices = np.flatnonzero((x[:-1] <= threshold) & (x[1:] > threshold)) + 1
    # Remove mechanical bounce / noise. Does not substitute for hardware pulse validation.
    minimum_period = max(1, round(fs * 60 / (6000 * pulses_per_rev)))
    edges = []
    for idx in indices.tolist():
        if not edges or idx - edges[-1] >= minimum_period:
            edges.append(idx)
    if len(edges) < 8:
        raise ValueError("Fewer than eight tachometer rising edges")
    periods = np.diff(np.asarray(edges, dtype=float)) / fs
    rpm = float(60.0 / (pulses_per_rev * np.median(periods)))
    interval_cv = float(np.std(periods) / max(np.mean(periods), 1e-12))
    return {"rpm": round(rpm, 3), "edge_count": len(edges),
            "interval_cv": round(interval_cv, 5), "pulses_per_rev": pulses_per_rev}


def issue(severity: str, code: str, message: str) -> dict:
    return {"severity": severity, "code": code, "message": message}


def validate_specimen(root: Path, specimen: dict, synthetic: bool) -> list[dict]:
    problems: list[dict] = []
    label = specimen.get("fault_label")
    if label not in LABELS:
        problems.append(issue("error", "INVALID_FAULT_LABEL", f"Unrecognized class {label!r}"))
    sid = specimen.get("specimen_id")
    if not isinstance(sid, str) or not sid.strip():
        problems.append(issue("error", "SPECIMEN_ID", "Physical specimen ID missing"))
    for key in ("bearing_model", "bearing_serial", "verification_method", "inspection_by", "verified_by"):
        if not str(specimen.get(key, "")).strip():
            problems.append(issue("error", "SPECIMEN_METADATA", f"Missing {key}"))
    if specimen.get("inspection_by") == specimen.get("verified_by"):
        problems.append(issue("error", "VERIFIER_NOT_INDEPENDENT", "Inspection and verification must be by different people"))
    if specimen.get("verification_status") != "independently_verified":
        problems.append(issue("error", "UNVERIFIED_FAULT_GROUND_TRUTH", "Physical fault evidence has not been independently verified"))
    evidence_path = specimen.get("evidence_path", "")
    try:
        evidence = safe_path(root, evidence_path)
        if not evidence.is_file():
            problems.append(issue("error", "EVIDENCE_MISSING", "Specimen inspection evidence file does not exist"))
        elif sha256_file(evidence) != specimen.get("evidence_sha256"):
            problems.append(issue("error", "EVIDENCE_HASH", "Specimen evidence SHA-256 mismatch"))
    except (ValueError, OSError) as exc:
        problems.append(issue("error", "EVIDENCE_PATH", str(exc)))
    if synthetic:
        problems.append(issue("error", "SYNTHETIC_NOT_FIELD", "Synthetic fixture is never eligible as an independent field dataset"))
    return problems


def validate_acquisition(meta: dict) -> list[dict]:
    p: list[dict] = []
    if meta.get("sample_clock") != "hardware_shared":
        p.append(issue("error", "UNSYNCED_CLOCKS", "All three channels must use validated shared hardware timing"))
    if meta.get("simultaneous_sampling") is not True:
        p.append(issue("error", "SIMULTANEITY_UNVERIFIED", "Simultaneous sampling must be validated; metadata alone is not proof"))
    if meta.get("channel_order") != CHANNELS:
        p.append(issue("error", "CHANNEL_ORDER", f"Expected exactly {CHANNELS}"))
    if meta.get("sample_rate_hz") != EXPECTED_RATE:
        p.append(issue("error", "SAMPLE_RATE_DECLARATION", "Expected 48,000 Hz in pilot"))
    if not isinstance(meta.get("pulses_per_rev"), int) or not 1 <= meta["pulses_per_rev"] <= 128:
        p.append(issue("error", "PPR", "Physical tachometer pulses_per_rev must be a positive integer"))
    for k in ("device_model", "device_serial", "signal_conditioner", "mic_model",
              "accel_model", "tach_model", "calibration_reference"):
        if not str(meta.get(k, "")).strip():
            p.append(issue("error", "INSTRUMENT_METADATA", f"Missing {k}"))
    return p


def check_record(root: Path, row: dict, acquisition: dict) -> tuple[dict, list[dict]]:
    findings: list[dict] = []
    data: dict[str, Any] = {"record_id": row.get("record_id"), "specimen_id": row.get("specimen_id")}
    expected_channels = acquisition.get("channel_order")
    for key in ("record_id", "specimen_id", "session_id", "operator_id", "capture_utc"):
        if not str(row.get(key, "")).strip():
            findings.append(issue("error", "RECORD_METADATA", f"Missing {key}"))
    if row.get("repeat_index") not in (1, 2, 3):
        findings.append(issue("error", "REPEAT_INDEX", "Pilot repeats must be 1..3"))
    if row.get("rpm_target") not in (900, 1200, 1500):
        findings.append(issue("error", "TARGET_RPM", "Pilot conditions are 900, 1200, 1500 RPM"))
    if row.get("load_n") not in (0, 20):
        findings.append(issue("error", "TARGET_LOAD", "Pilot conditions are 0 or 20 N (only if mechanically safe)"))
    try:
        distance = float(row.get("mic_distance_mm", -1))
        if not np.isfinite(distance) or not 100 <= distance <= 600:
            raise ValueError
    except (ValueError, TypeError):
        findings.append(issue("error", "MIC_PLACEMENT", "Microphone distance must be recorded in 100–600 mm setup range"))
    try:
        angle = float(row.get("mic_angle_deg", -1))
        if not np.isfinite(angle) or not 0 <= angle <= 180:
            raise ValueError
    except (ValueError, TypeError):
        findings.append(issue("error", "MIC_ANGLE", "Microphone angle must be recorded in degrees"))
    try:
        path = safe_path(root, row.get("wav_path", ""))
        if not path.is_file():
            raise FileNotFoundError(f"WAV missing: {path}")
        got_sha = sha256_file(path)
        data["wav_sha256"] = got_sha
        if got_sha != row.get("wav_sha256"):
            findings.append(issue("error", "WAV_HASH", "WAV SHA-256 differs from manifest"))
        fs, wav = wavfile.read(path)
        if wav.ndim != 2 or wav.shape[1] != 3:
            findings.append(issue("error", "WAV_CHANNELS", "Three channels mic, conditioned accel and conditioned tach required"))
            return data, findings
        if expected_channels != CHANNELS:
            findings.append(issue("error", "WAV_CHANNEL_META", "Acquisition channel mapping invalid"))
        if fs != EXPECTED_RATE:
            findings.append(issue("error", "WAV_SAMPLE_RATE", f"WAV has {fs} Hz, expected 48000"))
        wave = normalized_wave(wav)
        if not np.isfinite(wave).all():
            findings.append(issue("error", "NONFINITE", "Non-finite PCM samples"))
            return data, findings
        duration = len(wave) / fs
        data["duration_s"] = round(duration, 4)
        if duration < MIN_SECONDS:
            findings.append(issue("error", "SHORT_CAPTURE", f"Recording is {duration:.2f}s, needs >=10 s"))
        data["channel_rms_fraction_fs"] = [round(float(np.sqrt(np.mean(wave[:, k] ** 2))), 6) for k in range(3)]
        data["channel_peak_fraction_fs"] = [round(float(np.max(np.abs(wave[:, k]))), 6) for k in range(3)]
        for k, peak in enumerate(data["channel_peak_fraction_fs"]):
            if peak >= .995:
                findings.append(issue("error", "CLIPPING", f"Channel {CHANNELS[k]} meets/exceeds 99.5% full scale"))
            if data["channel_rms_fraction_fs"][k] < 1e-5:
                findings.append(issue("error", "SILENT_SENSOR", f"Channel {CHANNELS[k]} is almost silent"))
        try:
            tach = estimate_tach_rpm(wave[:, 2], fs, acquisition.get("pulses_per_rev", 1))
            data["tach"] = tach
            if tach["interval_cv"] > .05:
                findings.append(issue("error", "TACH_UNSTABLE", "Tach pulses jitter excessively or RPM varies"))
            if row.get("rpm_target") and abs(tach["rpm"] - row["rpm_target"]) / row["rpm_target"] > .05:
                findings.append(issue("error", "SPEED_MISMATCH", "Observed RPM differs from planned RPM by >5%"))
        except (ValueError, ZeroDivisionError) as exc:
            findings.append(issue("error", "TACH_INVALID", str(exc)))
    except (ValueError, OSError, FileNotFoundError, RuntimeError) as exc:
        findings.append(issue("error", "WAV_READ", str(exc)))
    return data, findings


def audit_manifest(manifest_path: Path) -> dict:
    manifest_path = Path(manifest_path)
    root = manifest_path.parent.resolve()
    m = json.loads(manifest_path.read_text(encoding="utf-8"))
    issues: list[dict] = []
    if m.get("schema_version") != "1.0":
        issues.append(issue("error", "SCHEMA_VERSION", "Requires schema_version 1.0"))
    if not str(m.get("site_id", "")).strip():
        issues.append(issue("error", "SITE_ID", "Site/facility ID is required"))
    synthetic = m.get("is_synthetic") is not False
    if synthetic:
        issues.append(issue("error", "NOT_REAL_FIELD_DATA", "Explicit is_synthetic: false required"))
    aq = m.get("acquisition", {})
    issues.extend(validate_acquisition(aq))
    specimen_index: dict[str, dict] = {}
    for sp in m.get("specimens", []):
        sid = sp.get("specimen_id", "")
        if sid in specimen_index:
            issues.append(issue("error", "DUPLICATE_SPECIMEN", f"Repeated physical ID {sid}"))
        else:
            specimen_index[sid] = sp
        issues.extend(validate_specimen(root, sp, synthetic))
    if not specimen_index:
        issues.append(issue("error", "NO_SPECIMENS", "No physical specimens documented"))
    seen_records: set[str] = set()
    summaries: list[dict] = []
    for r in m.get("records", []):
        rid = r.get("record_id", "")
        if rid in seen_records:
            issues.append(issue("error", "DUPLICATE_RECORD", f"Repeated recording ID {rid}"))
        seen_records.add(rid)
        if r.get("specimen_id") not in specimen_index:
            issues.append(issue("error", "UNKNOWN_SPECIMEN", f"Unknown specimen for record {rid}"))
        summary, problems = check_record(root, r, aq)
        summaries.append(summary)
        issues.extend({**p, "record_id": rid} for p in problems)
    if not summaries:
        issues.append(issue("error", "NO_RECORDINGS", "No actual recordings in manifest"))
    counts = Counter(x.get("fault_label") for x in specimen_index.values())
    coverage = {c: counts.get(c, 0) for c in sorted(LABELS)}
    if min(coverage.values()) < 3:
        issues.append(issue("error", "SPECIMEN_COVERAGE", "Pilot needs >=3 physically distinct specimens per fault/healthy class"))
    recorded = defaultdict(set)
    for r in m.get("records", []):
        recorded[r.get("specimen_id")].add((r.get("rpm_target"), r.get("load_n"), r.get("repeat_index")))
    expected = {(s, n, i) for s in (900, 1200, 1500) for n in (0, 20) for i in (1, 2, 3)}
    for sid in specimen_index:
        missing = expected - recorded[sid]
        if missing:
            issues.append(issue("warning", "INCOMPLETE_FACTORIAL", f"Specimen {sid} missing {len(missing)}/18 experimental combinations"))
    if not any(p["severity"] == "error" for p in issues):
        # WARNING: metadata review is necessary even if the automatic checks pass.
        issues.append(issue("warning", "HUMAN_REVIEW_REQUIRED", "Programmatic QA cannot verify actual machine faults, signal calibration, or physical shared timing"))
    return {"phase": "VII-V", "dataset_id": m.get("dataset_id"),
            "is_research_only": True, "files_evaluated": len(summaries),
            "specimens": len(specimen_index), "specimens_per_class": coverage,
            "qa_passed": not any(p["severity"] == "error" for p in issues),
            "training_eligible": not any(p["severity"] == "error" for p in issues) and not synthetic,
            "human_evidence_review_required": True, "issues": issues, "records": summaries}


def main(argv=None):
    p = argparse.ArgumentParser(description="Echo-Load VII-V: verify metadata, hashes, acoustic sensor channels and tachometry")
    p.add_argument("manifest", type=Path)
    p.add_argument("--out", type=Path, help="Write deterministic JSON report")
    args = p.parse_args(argv)
    report = audit_manifest(args.manifest)
    output = json.dumps(report, indent=2, sort_keys=True) + "\n"
    if args.out:
        args.out.parent.mkdir(parents=True, exist_ok=True)
        args.out.write_text(output, encoding="utf-8")
    else:
        print(output)
    return 0 if report["qa_passed"] else 2


if __name__ == "__main__":
    sys.exit(main())
