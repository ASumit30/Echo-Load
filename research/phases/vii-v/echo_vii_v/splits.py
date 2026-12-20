"""Research-only split plans that never leak a physical specimen into both sets.

A specimen-disjoint split on one laboratory does not imply across-laboratory
transfer. A site-disjoint evaluation is possible only after independent sites
actually contribute adequately verified samples.
"""
from __future__ import annotations
import argparse
import json
from pathlib import Path


def make_splits(manifest: dict) -> dict:
    specimens = manifest.get("specimens", [])
    records = manifest.get("records", [])
    site = manifest.get("site_id")
    if not site:
        raise ValueError("site_id is required")
    ids = [str(s["specimen_id"]) for s in specimens]
    if len(ids) != len(set(ids)) or not ids:
        raise ValueError("Specimen IDs must be unique and nonempty")
    expected = {str(s["specimen_id"]): s.get("fault_label") for s in specimens}
    if any(x not in {"healthy", "inner_race", "outer_race", "rolling_element"} for x in expected.values()):
        raise ValueError("Unknown or missing fault label")
    record_ids = [str(r["record_id"]) for r in records]
    if len(record_ids) != len(set(record_ids)):
        raise ValueError("Duplicate recording IDs")
    if not records:
        raise ValueError("No recordings")
    if any(str(r["specimen_id"]) not in expected for r in records):
        raise ValueError("Record references unknown specimen")
    folds = []
    for held in sorted(ids):
        train = [r["record_id"] for r in records if str(r["specimen_id"]) != held]
        test = [r["record_id"] for r in records if str(r["specimen_id"]) == held]
        if not train or not test:
            raise ValueError(f"Specimen {held} has no test data or no training data")
        train_labels = {expected[str(r["specimen_id"])] for r in records if str(r["specimen_id"]) != held}
        if train_labels != set(expected.values()):
            raise ValueError(f"Held-out {held}: one or more classes absent from training")
        if set(train) & set(test):
            raise AssertionError("Recording leakage")
        folds.append({"held_out_site_id": site, "held_out_specimen": held,
                      "train_record_ids": train, "test_record_ids": test,
                      "label": expected[held]})
    return {"phase": "VII-V", "split_type": "leave_one_physical_specimen_out",
            "site_id": site, "notes": [
                "Within-site split; does not validate cross-laboratory generalization",
                "Repeated recordings from the same physical bearing are always assigned together",
                "No metrics or accuracy were measured by this split generator",
                "Only independently verified, nonsynthetic data should be used for any model evaluation"
            ], "fold_count": len(folds), "folds": folds}


def main(argv=None):
    parser = argparse.ArgumentParser(description="Create leakage-resistant specimen splits; does not train a model")
    parser.add_argument("manifest", type=Path)
    parser.add_argument("--out", type=Path, required=True)
    args = parser.parse_args(argv)
    meta = json.loads(args.manifest.read_text())
    plan = make_splits(meta)
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(plan, indent=2, sort_keys=True)+"\n")
    print(f"Prepared {plan['fold_count']} specimen-disjoint folds; no model fitted")


if __name__ == "__main__":
    main()
