"""Create a deterministic, randomized prospective laboratory recording schedule.

This produces planned records, NOT measurements. A separate technician must
verify mechanical, electrical, guard and load-rating safety before any run.
"""
from __future__ import annotations
import argparse
import csv
import itertools
import json
from pathlib import Path
import random

SPEEDS = (900, 1200, 1500)
LOADS_N = (0, 20)  # illustrative conditional rig loads, NEVER universal bearing limits
REPEATS = (1, 2, 3)


def plan(specimens: list[dict], *, seed: int = 20261221) -> list[dict]:
    rng = random.Random(seed)
    sps = list(specimens)
    rng.shuffle(sps)
    scheduled: list[dict] = []
    for sp in sps:
        sid = sp["specimen_id"]
        combinations = list(itertools.product(SPEEDS, LOADS_N, REPEATS))
        rng.shuffle(combinations)
        for number, (rpm, load, repeat) in enumerate(combinations, 1):
            scheduled.append({"order": len(scheduled)+1, "specimen_id": sid,
                              "fault_label": sp["fault_label"],
                              "target_rpm": rpm, "load_n": load,
                              "repeat_index": repeat,
                              "record_id": f"{sid}_{rpm}rpm_{load}N_rep{repeat}",
                              "status": "PLANNED_NOT_RECORDED"})
    return scheduled


def main(argv=None):
    ap = argparse.ArgumentParser(description="Create a physically safe REVIEW-ONLY recording schedule")
    ap.add_argument("manifest", type=Path)
    ap.add_argument("--out", type=Path, required=True)
    ap.add_argument("--seed", type=int, default=20261221)
    args = ap.parse_args(argv)
    info = json.loads(args.manifest.read_text())
    table = plan(info["specimens"], seed=args.seed)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", newline="", encoding="utf-8") as fd:
        writer = csv.DictWriter(fd, fieldnames=list(table[0]))
        writer.writeheader()
        writer.writerows(table)
    print(f"Generated {len(table)} PLANNED recordings (not captured). Seed {args.seed}")


if __name__ == "__main__":
    main()
