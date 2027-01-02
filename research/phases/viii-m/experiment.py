"""Replay source and machine-local anomaly detectors on locked MFAD takes."""
import argparse
from collections import Counter
import hashlib
import importlib.util
import io
import json
import os
from pathlib import Path
import platform

import numpy as np
import pandas as pd
import scipy
from scipy.io import wavfile
from scipy.signal import resample_poly
import sklearn
from sklearn.metrics import roc_auc_score

HERE = Path(__file__).resolve().parent


def load_module(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


acquire = load_module("echo_viii_m_acquire", HERE / "acquire.py")
jk = load_module("echo_viii_jk_experiment", HERE.parent / "viii-jk/experiment.py")
bench, calibration, previous = jk.bench, jk.calibration, jk.previous
DEVICES = ("C1", "P1", "S1", "S2")
METHODS = ("frozen", "extended_rank", "robust_log", "fft_knn", "mel_autoencoder")
TRANSFORMS = (("frozen", calibration.frozen), ("extended_rank", calibration.extended_rank),
              ("robust_log", calibration.robust_log))


def load_target(root):
    rows = acquire.selections()
    if len({r["sha256"] for r in rows}) != len(rows):
        raise ValueError("A full target WAV appears more than once")
    result=[]
    for r in rows:
        raw=(root/r["path"]).read_bytes()
        if hashlib.sha256(raw).hexdigest()!=r["sha256"]:
            raise ValueError("Target WAV checksum mismatch: "+r["path"])
        sr, audio = wavfile.read(io.BytesIO(raw))
        duration = int(float(r["duration_s"]))
        if sr!=44100 or audio.ndim!=1 or audio.dtype!=np.int16 or len(audio)!=sr*duration:
            raise ValueError("Unexpected WAV format: "+r["path"])
        start=(duration//2)-1
        segment=audio[sr*start:sr*(start+2)].astype(float)/32768
        x=resample_poly(segment,160,441)
        if len(x)!=32000 or not np.isfinite(x).all():
            raise ValueError("Unexpected resampling result")
        clipped=int(np.count_nonzero((x < -1)|(x > 32767/32768)))
        pcm=np.rint(np.clip(x,-1,32767/32768)*32768).astype(np.int16)
        padded=np.zeros(160000,dtype=np.int16)
        padded[64000:96000]=pcm
        out=io.BytesIO()
        wavfile.write(out,16000,padded)
        item=dict(r)
        item["take"]=int(item["take"])
        item["truth"]=int(item["role"]=="anomaly_test")
        item["clip_samples"]=clipped
        item["feature"]=bench.extract(out.getvalue())
        result.append(item)
    for device in DEVICES:
        subset=[r for r in result if r["device"]==device]
        if Counter(r["role"] for r in subset)!=Counter(fit=3,reference=3,calibration=4,normal_test=10,anomaly_test=10):
            raise ValueError("Unexpected per-device roles")
        train={r["condition_id"] for r in subset if r["role"] in ("fit","reference","calibration")}
        test={r["condition_id"] for r in subset if r["role"] in ("normal_test","anomaly_test")}
        if len(train)!=1 or train & test:
            raise ValueError("Training and test condition overlap")
    return result


def role(items, dev, names):
    return [r for r in items if r["device"]==dev and r["role"] in names]


def summarize(rows, scores, threshold):
    if len(rows)!=20 or len(scores)!=20 or not np.isfinite(scores).all():
        raise ValueError("Expected finite scores for twenty test takes")
    y=np.array([r["truth"] for r in rows])
    if Counter(y)!=Counter({0:10,1:10}):
        raise ValueError("Invalid test labels")
    alarms=np.asarray(scores)>threshold
    per_condition={}
    for label in sorted({r["label"] for r in rows if r["truth"]}):
        mask=np.array([r["label"]==label for r in rows])
        per_condition[label]=dict(count=int(mask.sum()),hits=int(alarms[mask].sum()),
            dates=sorted({r["recording_date"] for r in rows if r["label"]==label}))
    return dict(threshold=float(threshold), alarms=[bool(x) for x in alarms],
                healthy=10, anomalies=10,
                false_alarms=int(alarms[y==0].sum()),hits=int(alarms[y==1].sum()),
                auc=float(roc_auc_score(y,scores)),
                pauc=float(roc_auc_score(y,scores,max_fpr=.1)),
                score_levels=int(len(np.unique(scores))),
                normal_test_dates=sorted({r["recording_date"] for r in rows if not r["truth"]}),
                anomaly_conditions=per_condition)


def target_calibration(values):
    if len(values)!=4:
        raise ValueError("Exactly four target-normal calibration scores required")
    threshold=calibration.conformal_cutoff(values,.2)
    if not np.isfinite(threshold) or np.isfinite(calibration.conformal_cutoff(values,.1)):
        raise ValueError("Unexpected split-conformal small-sample behavior")
    return threshold


def local_eval(items):
    body={m:{"per_device":{}} for m in ("frozen","extended_rank","robust_log","fft_knn")}
    for dev in DEVICES:
        train=role(items,dev,("fit","reference","calibration"))
        test=role(items,dev,("normal_test","anomaly_test"))
        if [r["role"] for r in train] != ["fit"]*3+["reference"]*3+["calibration"]*4:
            raise ValueError("Local role ordering changed")
        combined=train+test
        features=np.stack([r["feature"][0] for r in combined])
        spectrum=np.stack([r["feature"][2] for r in combined])
        raw=np.column_stack((bench.knn(features[:,:5],3),bench.knn(features[:,5:],3)))
        ref=raw[:3]
        for name,fn in TRANSFORMS:
            values=np.column_stack([fn(ref[:,j],raw[:,j]) for j in (0,1)]).max(axis=1)
            cal=values[3:7]
            scores=values[7:27]
            threshold=target_calibration(cal)
            body[name]["per_device"][dev]=dict(
                test_paths=[r["path"] for r in test],scores=[float(x) for x in scores],
                calibration_scores=[float(x) for x in cal],
                metrics=summarize(test,scores,threshold))
        values=bench.knn(spectrum,6)
        cal,scores=values[:4],values[4:24]
        body["fft_knn"]["per_device"][dev]=dict(
            test_paths=[r["path"] for r in test],scores=[float(x) for x in scores],
            calibration_scores=[float(x) for x in cal],
            metrics=summarize(test,scores,target_calibration(cal)))
    for method in body.values():
        method["macro_auc"]=float(np.mean([d["metrics"]["auc"] for d in method["per_device"].values()]))
    return body


def source_eval(sources,items):
    selected=[]
    for dev in DEVICES:
        selected+=role(items,dev,("calibration","normal_test","anomaly_test"))
    if len(selected)!=96:
        raise ValueError("Expected 16 calibration and 80 test target takes")
    prior=json.loads((HERE.parent/"viii-online/results.json").read_text())
    out={}
    for family,(source,old) in sources.items():
        values,raw,ae=previous.model_scores(source,selected)
        jk.replay_source(source,old,values,raw,family,prior)
        methods={}
        for name in METHODS:
            scores=values[name]
            source_threshold=calibration.conformal_cutoff(scores[12:24],.1)
            if np.isfinite(calibration.conformal_cutoff(scores[12:24],.05)):
                raise ValueError("Expected infinite 5% cutoff with 12 scores")
            per_device={}
            for i,dev in enumerate(DEVICES):
                subset=selected[i*24:(i+1)*24]
                cal=scores[40+i*24:44+i*24]
                test=scores[44+i*24:64+i*24]
                if [r["role"] for r in subset] != ["calibration"]*4+["normal_test"]*10+["anomaly_test"]*10:
                    raise ValueError("Target role ordering changed")
                threshold=target_calibration(cal)
                per_device[dev]=dict(test_paths=[r["path"] for r in subset[4:]],
                    scores=[float(x) for x in test],calibration_scores=[float(x) for x in cal],
                    source_only=summarize(subset[4:],test,source_threshold),
                    target_calibrated=summarize(subset[4:],test,threshold))
            methods[name]=dict(per_device=per_device,
                macro_auc=float(np.mean([v["source_only"]["auc"] for v in per_device.values()])))
        out[family]=dict(source_replayed=True,autoencoder=ae,methods=methods)
    return out


def main(args):
    if os.environ.get("FULL")=="1":
        raise ValueError("Unset FULL to preserve frozen two-second features")
    items=load_target(args.target)
    sources=previous.source(args.corpus)
    body=dict(phase="VIII-M",doi="10.5281/zenodo.25626424",protocol="PREREGISTRATION.md",
        selection_sha256=acquire.SELECTION_SHA,
        records=[{k:v for k,v in r.items() if k!="feature"} for r in items],
        clipped_samples=sum(r["clip_samples"] for r in items),
        samples=120*32000,
        environment=dict(python=platform.python_version(),numpy=np.__version__,
                         scipy=scipy.__version__,pandas=pd.__version__,sklearn=sklearn.__version__),
        source=source_eval(sources,items),local=local_eval(items))
    args.out.write_text(json.dumps(body,sort_keys=True,separators=(",", ":"))+"\n")


if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--target",type=Path,required=True)
    p.add_argument("--corpus",type=Path,required=True)
    p.add_argument("--out",type=Path,default=HERE/"results.json")
    main(p.parse_args())
