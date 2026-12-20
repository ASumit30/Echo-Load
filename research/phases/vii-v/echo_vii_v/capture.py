"""Optional capture through a laboratory-validated THREE-INPUT audio interface.

This is intentionally NOT a general sensor wiring guide. Never connect motor
mains, raw IEPE accelerometer, or tach TTL/industrial voltage directly to an
unprotected microphone/sound-card input. Use lab-certified conditioning and
verify ranges, wiring and shared timing with a supervisor before running.
"""
from __future__ import annotations
import argparse
from datetime import datetime, timezone
import hashlib
import json
from pathlib import Path
import sys

import numpy as np
from scipy.io import wavfile


def main(argv=None):
    p = argparse.ArgumentParser(description="Record THREE conditioned channels from a validated lab interface")
    p.add_argument("--out", required=True, type=Path)
    p.add_argument("--device", type=int, required=True, help="sounddevice input device index; list devices with python -m sounddevice")
    p.add_argument("--seconds", type=float, default=10.0)
    p.add_argument("--rate", type=int, default=48000)
    p.add_argument("--channels", type=int, default=3)
    p.add_argument("--confirm-conditioned-hardware", action="store_true", help="I verified the front-end and shared-clock DAQ with a qualified supervisor")
    args = p.parse_args(argv)
    if not args.confirm_conditioned_hardware:
        p.error("Explicit hardware-conditioning and shared-clock confirmation required")
    if args.rate != 48000 or args.channels != 3 or args.seconds < 10.0 or args.seconds > 60:
        p.error("Phase VII-V pilot requires 48 kHz, exactly 3 synchronized conditioned inputs, and 10–60 s")
    if args.out.exists() or args.out.with_suffix('.capture.json').exists():
        p.error("Refusing to overwrite an existing recording or capture metadata")
    try:
        import sounddevice as sd
    except ImportError:
        p.error("Install optional sounddevice package and a compatible lab audio interface")
    device = sd.query_devices(args.device, "input")
    if device["max_input_channels"] < 3:
        p.error("Selected device lacks 3 input channels")
    sd.check_input_settings(device=args.device, channels=3, samplerate=args.rate, dtype="float32")
    print("Recording only conditioned mic / accelerometer / tach inputs on a shared-clock device")
    started = datetime.now(timezone.utc).isoformat()
    x = sd.rec(round(args.rate * args.seconds), samplerate=args.rate,
               channels=3, device=args.device, dtype="float32", blocking=True)
    x = np.asarray(x, dtype=np.float32)
    if not np.isfinite(x).all() or np.max(np.abs(x)) >= 0.995:
        p.error("Nonfinite or near-clipped acquisition; refusing to save as valid research measurement")
    args.out.parent.mkdir(parents=True, exist_ok=True)
    wavfile.write(args.out, args.rate, x)
    sha = hashlib.sha256(args.out.read_bytes()).hexdigest()
    metadata = {"wav_path": str(args.out), "wav_sha256": sha,
                "captured_utc": started, "device_name": device["name"],
                "device_index": args.device, "input_channel_order": ["microphone", "accelerometer", "tachometer"],
                "sample_rate_hz": args.rate, "samples": len(x),
                "asserted_conditioning_verified": True,
                "label_status": "UNLABELED_UNVERIFIED",
                "note": "Do not train until fault evidence, RPM, and physical clock/conditioning are independently verified."}
    sidecar = args.out.with_suffix('.capture.json')
    sidecar.write_text(json.dumps(metadata, indent=2)+"\n")
    print("Captured raw WAV and sidecar; NOT a validated fault specimen:", args.out, sha)


if __name__ == "__main__":
    sys.exit(main())
