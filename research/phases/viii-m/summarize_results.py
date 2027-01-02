"""Export readable per-condition rows from the locked prediction JSON."""
import argparse
import csv
import json
from pathlib import Path

HERE=Path(__file__).resolve().parent
FIELDS=("mode","source","method","device","condition","anomaly_date",
        "anomaly_hits","anomaly_count","healthy_false_alarms","healthy_count","auc")


def export(source,out):
    p=json.loads(source.read_text())
    rows=[]
    def append(mode,src,method,device,metrics):
        for condition,body in metrics["anomaly_conditions"].items():
            rows.append(dict(mode=mode,source=src,method=method,device=device,
                condition=condition,anomaly_date=";".join(body["dates"]),
                anomaly_hits=body["hits"],anomaly_count=body["count"],
                healthy_false_alarms=metrics["false_alarms"],healthy_count=metrics["healthy"],
                auc=metrics["auc"]))
    for source,body in p["source"].items():
        for method,group in body["methods"].items():
            for device,entry in group["per_device"].items():
                for mode in ("source_only","target_calibrated"):
                    append(mode,source,method,device,entry[mode])
    for method,group in p["local"].items():
        for device,entry in group["per_device"].items():
            append("local","target",method,device,entry["metrics"])
    rows.sort(key=lambda x:(x["mode"],x["source"],x["method"],x["device"],x["condition"]))
    if len(rows)!=192:
        raise ValueError("Unexpected condition grid")
    with out.open("w",newline="") as f:
        w=csv.DictWriter(f,fieldnames=FIELDS,lineterminator="\n")
        w.writeheader();w.writerows(rows)


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--source",type=Path,default=HERE/"results.json")
    p.add_argument("--out",type=Path,default=HERE/"condition_summary.csv")
    a=p.parse_args();export(a.source,a.out)
