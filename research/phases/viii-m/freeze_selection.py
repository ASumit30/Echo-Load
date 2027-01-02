"""Select a fixed, metadata-only MFAD subset without opening audio."""
import argparse
import csv
import hashlib
from collections import Counter
from pathlib import Path

HERE = Path(__file__).resolve().parent
META_MD5 = "720831112f09a69c204c6e40b765e94c"
SHA_LIST_MD5 = "26786a559c5f7b768e372c90c35ad3af"
DEVICES = ("C1", "P1", "S1", "S2")
FIELDS = ("path", "zip_file", "device", "role", "label", "recording_mode",
          "recording_date", "condition_id", "take", "duration_s", "sample_rate_hz", "bit_depth", "sha256")


def freeze(metadata, checksums, out):
    raw = metadata.read_bytes()
    sums = checksums.read_bytes()
    if hashlib.md5(raw).hexdigest() != META_MD5 or hashlib.md5(sums).hexdigest() != SHA_LIST_MD5:
        raise ValueError("Publisher metadata checksum mismatch")
    with metadata.open(newline="") as f:
        rows = list(csv.DictReader(f))
    check = {}
    for line in sums.decode().splitlines():
        sha, path = line.split(maxsplit=1)
        check[path.strip()] = sha
    picked = []
    for r in rows:
        if r["microphone"] != "shotgun (AT8015)" or r["channel"] != "CH1":
            continue
        dev = r["devices_running"]
        if dev not in DEVICES:
            continue
        mode, case, take = r["recording_mode"], r["case"], int(r["take"])
        if case == "1" and mode == "cnt" and r["label"] == "normal":
            role = "fit" if take <= 3 else "reference" if take <= 6 else "calibration"
        elif case == "1" and mode == "ind" and r["label"] == "normal":
            role = "normal_test"
        elif case == "2" and mode == "ind" and r["anomalous_device"] == dev:
            role = "anomaly_test"
        else:
            continue
        if check.get(r["path"]) != r["sha256"]:
            raise ValueError("Publisher checksums disagree for " + r["path"])
        picked.append({k:(dev if k == "device" else role if k == "role" else r[k]) for k in FIELDS})
    picked.sort(key=lambda r:(DEVICES.index(r["device"]),
                ("fit","reference","calibration","normal_test","anomaly_test").index(r["role"]),
                r["label"],int(r["take"])))
    if len(picked) != 120 or len({r["path"] for r in picked}) != 120:
        raise ValueError("Expected 120 unique selected WAV paths")
    for d in DEVICES:
        subset = [r for r in picked if r["device"] == d]
        if Counter(r["role"] for r in subset) != Counter(fit=3,reference=3,calibration=4,normal_test=10,anomaly_test=10):
            raise ValueError("Unexpected per-device selection: " + d)
        labels = Counter(r["label"] for r in subset if r["role"] == "anomaly_test")
        if len(labels) != 2 or sorted(labels.values()) != [5, 5]:
            raise ValueError("Unexpected anomalous condition distribution: " + d)
        train_ids = {r["condition_id"] for r in subset if r["role"] in ("fit","reference","calibration")}
        test_ids = {r["condition_id"] for r in subset if r["role"] in ("normal_test","anomaly_test")}
        if len(train_ids) != 1 or train_ids & test_ids:
            raise ValueError("Training and test recording conditions overlap: " + d)
    with out.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator="\n")
        w.writeheader()
        w.writerows(picked)
    print("Locked 120 original-file identities before opening target audio:",out)


if __name__ == "__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--metadata",type=Path,required=True)
    p.add_argument("--checksums",type=Path,required=True)
    p.add_argument("--out",type=Path,default=HERE/"selection.csv")
    a=p.parse_args()
    freeze(a.metadata,a.checksums,a.out)
