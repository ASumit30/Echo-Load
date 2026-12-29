"""Evaluate unchanged source models on the preregistered six added fault types."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from math import gcd
from pathlib import Path

import numpy as np
import pandas as pd
from scipy.io import wavfile
from scipy.signal import resample_poly

import benchmark as b
from acquire import PHONES,catalog
from acquire_extension import FAULTS, locked

HERE=Path(__file__).resolve().parent

def additional(cache):
    reserve=catalog()
    lock=locked()
    rows=[]
    for phone in PHONES:
        for fault in FAULTS:
            for speed in range(1,5):
                for load in (0,1):
                    name=f"{phone}-{fault}-{speed}-{load}.csv"
                    path=cache/phone/name
                    h=sha256(path.read_bytes()).hexdigest()
                    match=[r for r in reserve if r["filename"]==name and r["sha256"]==h]
                    if len(match)!=1 or h!=lock[name]["sha256"] or match[0]["id"]!=lock[name]["id"]:
                        raise ValueError("Unverified new target "+name)
                    with path.open(newline="") as f:
                        header=next(csv.DictReader(f))
                    fs=int(header["acoustic_sampling_frequency_set"])
                    real=float(header["acoustic_sampling_frequency_real"])
                    if fs!=44100 or not 40000<=real<=48000:
                        raise ValueError("Invalid sample-rate metadata "+name)
                    x=pd.read_csv(path,usecols=["acoustic"],dtype={"acoustic":"float64"})["acoustic"].to_numpy()
                    if not np.isfinite(x).all() or len(x)<2*fs:
                        raise ValueError("Invalid target waveform "+name)
                    start=(len(x)-2*fs)//2
                    g=gcd(fs,16000)
                    signal=resample_poly(x[start:start+2*fs],16000//g,fs//g)
                    if len(signal)!=32000:
                        raise ValueError("Unexpected resampling")
                    clipped=int(np.sum((signal < -1)|(signal>32767/32768)))
                    pcm=np.rint(np.clip(signal,-1,32767/32768)*32768).astype(np.int16)
                    wav=np.zeros(160000,dtype=np.int16)
                    wav[64000:96000]=pcm
                    buf=io.BytesIO()
                    wavfile.write(buf,16000,wav)
                    rows.append(dict(phone=phone,name=name,sha256=h,id=match[0]["id"],
                        folder=match[0]["folder"],truth=1,speed_index=speed,load_index=load,
                        rate_setting=fs,rate_reported=real,rate_used=fs,samples=len(x),
                        clipped_samples=clipped,condition=fault,feature=b.bench.extract(buf.getvalue())))
    if len(rows)!=96 or len({r["sha256"] for r in rows})!=96:
        raise ValueError("Incomplete or duplicated extension")
    return rows

def summary(rows):
    return b.metrics([r["truth"] for r in rows],[r["alarm"] for r in rows],
                     [r["score"] for r in rows])

def run(cache,corpus):
    sources=b.source(corpus)
    target=b.prepare_target(cache,"nominal")
    for r in target:
        r["condition"]="H-H" if r["truth"]==0 else "F-B"
    target.extend(additional(cache))
    prior=json.loads((HERE/"results.json").read_text())
    out={"phase":"VIII online extension","sample_rate_treatment":"nominal",
         "target_count":len(target),"baseline_commit":"a6bce10cc1beb2169dae5f571e9a01550d0dcf17",
         "methods":{}}
    if (len(target)!=128 or len({r["sha256"] for r in target})!=128 or
            Counter(r["condition"] for r in target)!={x:16 for x in ("H-H","F-B",*FAULTS)}):
        raise ValueError("Target grid inconsistent")
    for family,(items,old) in sources.items():
        scores,raw,ae=b.model_scores(items,target)
        result={"autoencoder":ae,"methods":{}}
        for method,arr in scores.items():
            previous=prior["rates"]["nominal"][family]["methods"][method]
            threshold=b.calibration.conformal_cutoff(arr[12:24],.1)
            if not np.isclose(threshold,previous["threshold"],rtol=0,atol=1e-12):
                raise ValueError("Original threshold changed")
            all_target=[]
            for r,value in zip(target,arr[40:]):
                data={k:v for k,v in r.items() if k!="feature"}
                data["score"]=float(value)
                data["alarm"]=bool(value>threshold)
                all_target.append(data)
            previous_rows=previous["predictions"][16:]
            if len(previous_rows)!=32:
                raise ValueError("Original result changed")
            for a,c in zip(all_target[:32],previous_rows):
                if (a["sha256"]!=c["sha256"] or a["alarm"]!=c["alarm"] or
                        not np.isclose(a["score"],c["score"],rtol=1e-10,atol=1e-10)):
                    raise ValueError("Original target prediction changed")
            normals=[r for r in all_target if r["condition"]=="H-H"]
            conditions={}
            for fault in ("F-B",*FAULTS):
                cond=[r for r in all_target if r["condition"]==fault]
                group=normals+cond
                phones={}
                for p in PHONES:
                    phones[p]=summary([r for r in group if r["phone"]==p])
                conditions[fault]={"overall":summary(group),"by_phone":phones}
            result["methods"][method]=dict(threshold=float(threshold),conditions=conditions,
                                            predictions=all_target)
        out["methods"][family]=result
    return out

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--target",type=Path,default=Path("private-viii/target"))
    ap.add_argument("--corpus",type=Path,default=Path("Echo-Load-Phase-3-WAV-Corpus.zip"))
    ap.add_argument("--out",type=Path,default=HERE/"extension_results.json")
    a=ap.parse_args()
    a.out.write_text(json.dumps(run(a.target,a.corpus),sort_keys=True,separators=(",",":"))+"\n")
