"""Acquire only the 60 original Ottawa MAT files; verify two hash sources."""
import argparse
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import time
from zipfile import BadZipFile

import requests
from remotezip import RemoteZip

HERE = Path(__file__).resolve().parent
REGISTRY = HERE.parent / "vii-y/snapshot/registry.csv"
METADATA = "https://data.mendeley.com/public-api/datasets/y2px5tg92h"
ZIP = "https://data.mendeley.com/public-api/zip/y2px5tg92h/download/5"


def expected_names():
    names = []
    for i in range(1, 21):
        family = "I" if i <= 5 else "O" if i <= 10 else "B" if i <= 15 else "C"
        names.extend((f"H_{i}_0.mat", f"{family}_{i}_1.mat", f"{family}_{i}_2.mat"))
    return names


def registry_hashes():
    with REGISTRY.open(newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["source"] == "Ottawa"]
    h = {r["path"]: r["sha256"] for r in rows}
    if len(rows) != 60 or set(h) != set(expected_names()):
        raise ValueError("Prior registry must contain all 60 unique Ottawa recordings")
    return h


def acquire(out, workers):
    resp = requests.get(METADATA, timeout=60)
    resp.raise_for_status()
    meta = resp.json()
    if meta.get("version") != 5 or meta.get("doi", {}).get("id") != "10.17632/y2px5tg92h.5":
        raise ValueError("Publisher metadata no longer corresponds to version 5")
    entries = [f for f in meta["files"] if f["filename"].endswith(".mat")]
    official = {f["filename"]: f["content_details"]["sha256_hash"] for f in entries}
    expected = registry_hashes()
    if len(entries) != 60 or official != expected:
        raise ValueError("Publisher file hashes disagree with the archived registry")
    out.mkdir(parents=True, exist_ok=True)
    missing = []
    for name in expected_names():
        path = out / name
        if path.exists():
            if hashlib.sha256(path.read_bytes()).hexdigest() != expected[name]:
                raise ValueError("Existing target file failed SHA-256: " + name)
        else:
            missing.append(name)

    def worker(names):
        if not names:
            return
        # Each thread owns its RemoteZip stream: streams are not thread-safe.
        with RemoteZip(ZIP) as z:
            catalog = {}
            for entry in z.infolist():
                name = entry.filename.rsplit("/", 1)[-1]
                if name in expected:
                    if name in catalog:
                        raise ValueError("Ambiguous original member: " + name)
                    catalog[name] = entry.filename
            if set(catalog) != set(expected):
                raise ValueError("Archive membership differs from version-5 metadata")
            for name in names:
                for attempt in range(3):
                    try:
                        raw = z.read(catalog[name])
                        if hashlib.sha256(raw).hexdigest() != expected[name]:
                            raise ValueError("Publisher and registry SHA mismatch: " + name)
                        tmp = out / (name + ".part")
                        tmp.write_bytes(raw)
                        tmp.replace(out / name)
                        print("verified", name, flush=True)
                        break
                    except (requests.RequestException, OSError, BadZipFile):
                        if attempt == 2:
                            raise
                        time.sleep(attempt + 1)
    groups = [missing[i::workers] for i in range(workers)]
    with ThreadPoolExecutor(max_workers=workers) as pool:
        for task in [pool.submit(worker, group) for group in groups]:
            task.result()
    print("Verified 60 original MAT files in", out, flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("private-viiil/ottawa"))
    p.add_argument("--workers", type=int, default=4, choices=(1, 2, 3, 4))
    args = p.parse_args()
    acquire(args.out, args.workers)
