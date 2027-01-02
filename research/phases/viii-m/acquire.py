"""Selectively download and checksum the preregistered MFAD WAV files."""
import argparse
from concurrent.futures import ThreadPoolExecutor, as_completed
import csv
import hashlib
import json
from pathlib import Path
import threading
import time

import requests
from remotezip import RemoteZip

HERE = Path(__file__).resolve().parent
SELECTION_SHA = "7a98b5e9d320c9a1396222b62b2e6e3508e69d8a1516d62a332dade7850aadf7"
API = "https://zenodo.org/api/records/25626424"


class TimedSession(requests.Session):
    def request(self, method, url, **kwargs):
        kwargs.setdefault("timeout", 90)
        return super().request(method, url, **kwargs)


def selections():
    path = HERE / "selection.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest() != SELECTION_SHA:
        raise ValueError("Pre-registered selection changed")
    with path.open(newline="") as f:
        rows = list(csv.DictReader(f))
    if len(rows) != 120 or len({r["path"] for r in rows}) != 120:
        raise ValueError("Unexpected selection")
    for r in rows:
        p = Path(r["path"])
        if p.is_absolute() or ".." in p.parts or not r["path"].startswith("shotgun/"):
            raise ValueError("Unsafe source path")
    return rows


def acquire(out, workers):
    records = selections()
    response = requests.get(API, timeout=60)
    response.raise_for_status()
    catalog = response.json()
    if catalog.get("doi") != "10.5281/zenodo.25626424":
        raise ValueError("Unexpected Zenodo record")
    urls = {f["key"]: f["links"]["self"] for f in catalog["files"]}
    if any(r["zip_file"] not in urls for r in records):
        raise ValueError("A locked ZIP is missing from publisher record")
    remaining = []
    for r in records:
        dest = out / r["path"]
        if dest.exists():
            if hashlib.sha256(dest.read_bytes()).hexdigest() != r["sha256"]:
                raise ValueError("Existing WAV checksum mismatch: " + r["path"])
        else:
            remaining.append(r)

    local = threading.local()

    def transfer(r):
        for attempt in range(3):
            try:
                # A ZIP reader belongs to one thread, never shared between threads.
                if not hasattr(local, "archives"):
                    local.archives = {}
                key = r["zip_file"]
                if key not in local.archives:
                    local.archives[key] = RemoteZip(urls[key], session=TimedSession())
                raw = local.archives[key].read(r["path"])
                if hashlib.sha256(raw).hexdigest() != r["sha256"]:
                    raise ValueError("Publisher SHA-256 mismatch: " + r["path"])
                dest = out / r["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                tmp = dest.with_suffix(dest.suffix + ".part")
                tmp.write_bytes(raw)
                tmp.replace(dest)
                return r["path"]
            except (requests.RequestException, OSError, EOFError) as exc:
                if hasattr(local, "archives"):
                    for z in local.archives.values():
                        z.close()
                    local.archives = {}
                if attempt == 2:
                    raise RuntimeError("Download failed: " + r["path"]) from exc
                time.sleep(attempt + 1)
        raise RuntimeError("Unreachable")

    with ThreadPoolExecutor(max_workers=workers) as pool:
        tasks = [pool.submit(transfer, r) for r in remaining]
        for i, future in enumerate(as_completed(tasks), 1):
            print(f"verified {i}/{len(tasks)} {future.result()}", flush=True)
    print("Verified all 120 preregistered originals", flush=True)


if __name__ == "__main__":
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=Path("private-viiim/audio"))
    p.add_argument("--workers", type=int, choices=(1,2,3,4), default=4)
    a = p.parse_args()
    acquire(a.out, a.workers)
