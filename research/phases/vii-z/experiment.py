"""Frozen three-class audio transfer experiment. No dataset adaptation."""
import argparse
from collections import Counter
import csv
from hashlib import sha256
import io
import json
from pathlib import Path
import platform
import struct
import sys
from xml.etree import ElementTree as ET
import zipfile

import numpy as np
import scipy
from scipy import signal, io as sio
import sklearn
from sklearn.metrics import confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

HERE = Path(__file__).resolve().parent
PINNED = {
    HERE.parent/"vii-s/run_cross_lab.py":"d4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a",
    HERE.parent/"vii-w-online/run_ahu.py":"2a4c58e156f1d706eae7539bd4c4369ed5df8923cd08c22b1275104691a4c036",
    HERE.parent/"vii-y/snapshot/registry.csv":"a0d8d4fa7b063674377596c32e5ca4dab53812d05f6a8882e6445aa46aa4cfc8",
}
for path, expected in PINNED.items():
    if sha256(path.read_bytes()).hexdigest()!=expected:
        raise ValueError("Frozen dependency mismatch: "+str(path))
sys.path.insert(0, str(HERE.parent/"vii-s"))
sys.path.insert(0, str(HERE.parent/"vii-w-online"))
import run_cross_lab as base
import run_ahu as ahu

LABELS = ["normal", "inner", "outer"]
METHODS = ["hybrid", "envelope", "order", "fusion", "speed"]
ORDER_EDGES = np.linspace(0.5, 20, 25)

def bearing_frequencies(rpm, balls, diameter, pitch, angle_deg=0):
    if rpm <= 0 or balls < 1 or diameter <= 0 or pitch <= diameter:
        raise ValueError("Invalid bearing dimensions")
    fr = rpm / 60
    ratio = diameter / pitch * np.cos(np.deg2rad(angle_deg))
    return {"bpfo": balls*fr/2*(1-ratio), "bpfi": balls*fr/2*(1+ratio),
            "ftf": fr/2*(1-ratio),
            "bsf": pitch*fr/(2*diameter)*(1-ratio**2)}

def extract(x, fs, rpm):
    if not np.isfinite(rpm) or rpm <= 0:
        raise ValueError("Invalid supplied speed")
    x = np.asarray(x, dtype=np.float64)
    if len(x) < 2*fs or not np.isfinite(x[:2*fs]).all():
        raise ValueError("Missing or invalid waveform")
    from math import gcd
    g = gcd(16000,fs)
    x = signal.resample_poly(x[:2*fs],16000//g,fs//g)
    if len(x) != 32000:
        raise ValueError("Unexpected resampled size")
    x = x - x.mean()
    x = x/max(np.sqrt(np.mean(x*x)+1e-20),1e-10)
    f,p = signal.welch(x,fs=16000,nperseg=4096,noverlap=2048)
    fft = base.logbands(f,p,base.FFT_EDGES)
    env = np.abs(signal.hilbert(signal.sosfiltfilt(base.FILTER,x)))
    env -= env.mean()
    ef,ep = signal.welch(env,fs=16000,nperseg=16384,noverlap=8192)
    envelope = base.logbands(ef,ep,base.ENV_EDGES)
    # Bin average in shaft orders; positive-width bins must contain FFT samples.
    order = ef/(rpm/60)
    values = []
    for lo,hi in zip(ORDER_EDGES[:-1],ORDER_EDGES[1:]):
        sel = (order>=lo)&(order<hi)
        if not np.any(sel):
            raise ValueError("Insufficient spectral resolution")
        values.append(np.log10(np.mean(ep[sel])+1e-20))
    values = np.array(values)
    order_shape = (values-values.mean())/(values.std()+1e-6)
    env_shape = (envelope-envelope.mean())/(envelope.std()+1e-6)
    hybrid = np.r_[fft,envelope]
    return {"hybrid":hybrid,"envelope":env_shape,"order":order_shape,
            "fusion":np.r_[hybrid,order_shape],"speed":np.array([rpm])}

def raw(row, cache, fstf_zip):
    src,name = row["source"],row["path"]
    if src=="FSTF":
        b = fstf_zip.read(name)
    else:
        folder = {"Ottawa":"ottawa","AHU":"ahu","MCAD":"mcad"}[src]
        b = (cache/folder/Path(name).name).read_bytes()
    if sha256(b).hexdigest()!=row["sha256"]:
        raise ValueError("Original hash mismatch: " + name)
    fs = int(row["hz"])
    if src=="MCAD":
        start,length = struct.unpack_from("<QQ",b,44)
        if start != b.index(b"</Storage>")+10 or b[start:start+4]!=b"M<+\x1a":
            raise ValueError("Unexpected BKC header")
        doc=ET.fromstring(b[b.index(b"<?xml"):start])
        ch=[s for s in doc.findall("./ClockSource/Table/Sequence")
            if s.findtext("General/IsPrimaryData")=="True"]
        if [s.findtext("Interpretation/Unit/Part/Text") for s in ch]!=["V","Pa","Pa"]:
            raise ValueError("Unexpected BKC units")
        if len(ch)!=3 or any(s.get("DataType")!="Single" or
               s.findtext("ChannelInformation/SamplingPeriod")!="7056000" or
               s.findtext("File")!=".Part0" or
               float(s.findtext("Interpretation/Scale"))!=1 or
               float(s.findtext("Interpretation/Offset"))!=0 for s in ch):
            raise ValueError("Unexpected BKC channel encoding")
        h=struct.unpack_from("<23I",b,start)
        if ((h[4],h[6],h[7])!=(19660800,4096,3) or length!=92+h[4]*12
                or start+length>len(b) or tuple(h[8::5])!=(0,2,4)
                or [s.get("Id") for s in ch]!=["0","2","4"]):
            raise ValueError("Unexpected BKC layout")
        arr=np.frombuffer(b,dtype="<f4",count=16*3*4096,offset=start+92).reshape(16,3,4096)
        return arr[:,1,:].reshape(-1).copy(),fs
    mat=sio.loadmat(io.BytesIO(b),squeeze_me=True)
    if src=="FSTF":
        x=mat["x"]
    elif src=="Ottawa":
        x=mat[Path(name).stem][:,1]
    else:
        if int(mat["fs"])!=fs:
            raise ValueError("AHU rate mismatch")
        x=mat["Datas"]
    return np.asarray(x).ravel(),fs

def score(truth,pred):
    labels=np.asarray(truth)
    pred=np.asarray(pred)
    cm=confusion_matrix(labels,pred,labels=LABELS)
    return {"n":len(labels),"correct":int((labels==pred).sum()),
            "accuracy":float(np.mean(labels==pred)),
            "macro_f1":float(f1_score(labels,pred,labels=LABELS,average="macro",zero_division=0)),
            "confusion":cm.tolist(),
            "recall":{k:float(cm[i,i]/cm[i].sum()) if cm[i].sum() else None for i,k in enumerate(LABELS)},
            "healthy_false_alarms":int(cm[0,1:].sum()),"healthy_count":int(cm[0].sum())}

def run(cache):
    with (HERE.parent/"vii-y/snapshot/registry.csv").open(newline="") as fp:
        rows=[r for r in csv.DictReader(fp) if r["target3"] and r["verification"]=="decoded"]
    if Counter(r["partition"] for r in rows)!={"fit":58,"validation":42,"transfer":27}:
        raise ValueError("Registry selection changed")
    if len({r["sha256"] for r in rows})!=127:
        raise ValueError("Duplicate originals")
    for key in ("lab","rig","machine","specimen","session"):
        groups={}
        for r in rows:
            if r[key] and groups.setdefault(r[key],r["partition"])!=r["partition"]:
                raise ValueError("Group overlap "+key)
    for r in rows:
        if r["partition"]=="fit" and r["source"] not in ("FSTF","Ottawa"):
            raise ValueError("Unknown fitting source")
    with zipfile.ZipFile(cache/"fstf.zip") as z:
        for r in rows:
            x,fs=raw(r,cache,z)
            r["features"]=extract(x,fs,float(r["rpm"]))
    fit=[r for r in rows if r["partition"]=="fit"]
    output={"labels":LABELS,"count":len(rows),
            "environment":{"python":platform.python_version(),"numpy":np.__version__,
                           "scipy":scipy.__version__,"sklearn":sklearn.__version__},
            "methods":{}}
    for method in METHODS:
        X=np.stack([r["features"][method] for r in fit])
        model=make_pipeline(StandardScaler(),SVC(C=2,gamma="scale",class_weight="balanced"))
        model.fit(X,[r["target3"] for r in fit])
        predictions=[]
        for part in ("validation","transfer"):
            subset=[r for r in rows if r["partition"]==part]
            y=model.predict(np.stack([r["features"][method] for r in subset]))
            for r,p in zip(subset,y):
                predictions.append({k:r[k] for k in ("source","path","sha256","rpm","load","microphone",
                                                     "specimen","session","partition","target3")}|{"prediction":str(p)})
        item={"predictions":predictions,"groups":{}}
        for source,mic in [("AHU","DM"),("AHU","PM"),("MCAD",None)]:
            subset=[r for r in predictions if r["source"]==source and (mic is None or r["microphone"]==mic)]
            item["groups"][source if mic is None else source+"_"+mic]=score(
                [r["target3"] for r in subset],[r["prediction"] for r in subset])
        mc=[r for r in predictions if r["source"]=="MCAD"]
        item["mcad_by_speed"]={v:score([r["target3"] for r in mc if r["rpm"]==v],
                                       [r["prediction"] for r in mc if r["rpm"]==v])
                               for v in sorted({r["rpm"] for r in mc})}
        item["mcad_by_load"]={v:score([r["target3"] for r in mc if r["load"]==v],
                                      [r["prediction"] for r in mc if r["load"]==v])
                              for v in sorted({r["load"] for r in mc})}
        output["methods"][method]=item
    return output

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("cache",type=Path)
    parser.add_argument("--out",type=Path,required=True)
    args=parser.parse_args()
    args.out.write_text(json.dumps(run(args.cache),indent=2,sort_keys=True)+"\n")
