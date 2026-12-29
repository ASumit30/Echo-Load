"""Reproduce two VII-K folds, then evaluate on the fixed IM-VACD sample."""
import argparse
import csv
from collections import Counter
from hashlib import sha256
import io
import json
from pathlib import Path
import platform
import warnings
from zipfile import ZipFile

import numpy as np
import pandas as pd
import scipy
from scipy.io import wavfile
from scipy.signal import resample_poly
import sklearn
from sklearn.exceptions import ConvergenceWarning
from sklearn.metrics import roc_auc_score
from sklearn.neural_network import MLPRegressor
from sklearn.preprocessing import StandardScaler

from acquire import PHONES,catalog,locked
from frozen import archived,load_bench,load_calibration

HERE=Path(__file__).resolve().parent
bench=load_bench()
calibration=load_calibration()
CORPUS_SHA="a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41"
METHODS=("frozen","extended_rank","robust_log","fft_knn","mel_autoencoder")

def digest(data):
    return sha256(data).hexdigest()

def prepare_target(cache, rate_kind):
    if rate_kind not in ("nominal","reported"):
        raise ValueError("Unknown sample-rate treatment")
    reserve=catalog()
    lock=locked()
    outputs=[]
    for phone in PHONES:
        for cls in ("H-H","F-B"):
            for speed in range(1,5):
                for load in (0,1):
                    name=f"{phone}-{cls}-{speed}-{load}.csv"
                    path=cache/phone/name
                    raw=path.read_bytes()
                    h=digest(raw)
                    matches=[r for r in reserve if r["filename"]==name and r["sha256"]==h]
                    if (len(matches)!=1 or h!=lock[name]["sha256"] or
                            matches[0]["id"]!=lock[name]["id"]):
                        raise ValueError("Target SHA mismatch: "+name)
                    with path.open(newline="") as stream:
                        row=next(csv.DictReader(stream))
                    if int(row["acoustic_sampling_frequency_set"])!=44100:
                        raise ValueError("Unexpected nominal sample rate")
                    estimated=float(row["acoustic_sampling_frequency_real"])
                    if not 40000<=estimated<=48000:
                        raise ValueError("Implausible reported sample rate")
                    fs=44100 if rate_kind=="nominal" else round(estimated)
                    x=pd.read_csv(path,usecols=["acoustic"],dtype={"acoustic":"float64"})["acoustic"].to_numpy()
                    if not np.isfinite(x).all() or len(x)<2*fs:
                        raise ValueError("Target audio missing or nonfinite")
                    begin=(len(x)-2*fs)//2
                    chunk=x[begin:begin+2*fs]
                    from math import gcd
                    g=gcd(fs,16000)
                    resampled=resample_poly(chunk,16000//g,fs//g)
                    if len(resampled)!=32000:
                        raise ValueError("Resampling output length")
                    clipped=int(np.sum((resampled < -1) | (resampled > 32767/32768)))
                    pcm=np.rint(np.clip(resampled,-1,32767/32768)*32768).astype(np.int16)
                    padded=np.zeros(160000,dtype=np.int16)
                    padded[64000:96000]=pcm
                    wav=io.BytesIO()
                    wavfile.write(wav,16000,padded)
                    feat=bench.extract(wav.getvalue())
                    outputs.append(dict(phone=phone,name=name,sha256=h,id=matches[0]["id"],
                        folder=matches[0]["folder"],truth=int(cls=="F-B"),speed_index=speed,
                        load_index=load,rate_setting=44100,rate_reported=estimated,
                        rate_used=fs,samples=len(x),clipped_samples=clipped,feature=feat))
    if len(outputs)!=32 or len({r["sha256"] for r in outputs})!=32:
        raise ValueError("Incomplete target selection")
    return outputs

def source(corpus):
    if digest(corpus.read_bytes())!=CORPUS_SHA:
        raise ValueError("DCASE archive mismatch")
    inv=pd.read_csv(io.BytesIO(archived("frozen/dcase/inventory.csv")))
    old=pd.read_csv(io.BytesIO(archived("frozen/dcase/scores.csv")))
    out={}
    with ZipFile(corpus) as z:
        for family in ("fan","pump"):
            sub=inv[inv.family==family]
            parts=[sub[(sub.unit!=family+"-06")&(sub.role==role)] for role in ("fit","norm","cal")]
            parts.append(sub[(sub.unit==family+"-06")&(sub.role=="test")])
            if [len(p) for p in parts]!=[24,12,12,16]:
                raise ValueError("Source audit split changed")
            items=[]
            for part in parts:
                for r in part.itertuples():
                    raw=z.read("raw/"+r.path)
                    if digest(raw)!=r.sha:
                        raise ValueError("Source WAV checksum mismatch")
                    items.append(dict(sha256=r.sha,truth=int(r.y),feature=bench.extract(raw)))
            if any(r["truth"] for r in items[:48]) or len({r["sha256"] for r in items})!=64:
                raise ValueError("Source split has labels or identity leakage")
            out[family]=(items,old[old.unit==family+"-06"])
    return out

def model_scores(items, target):
    all_items=items+target
    v=np.stack([r["feature"][0] for r in all_items])
    spect=np.stack([r["feature"][2] for r in all_items])
    mels=np.stack([r["feature"][3] for r in all_items])
    raw=np.column_stack((bench.knn(v[:,:5],24),bench.knn(v[:,5:],24)))
    ref=raw[:12]
    scores={}
    for name,fn in (("frozen",calibration.frozen),
                    ("extended_rank",calibration.extended_rank),
                    ("robust_log",calibration.robust_log)):
        scores[name]=np.column_stack([fn(ref[:,j],raw[:,j]) for j in (0,1)]).max(axis=1)
    scores["fft_knn"]=bench.knn(spect,24)
    mel_train=mels[:24].reshape(-1,200)
    scaler=StandardScaler().fit(mel_train)
    train=scaler.transform(mel_train)
    with warnings.catch_warnings(record=True) as collected:
        warnings.simplefilter("always",ConvergenceWarning)
        net=MLPRegressor(hidden_layer_sizes=(64,8,64),random_state=42,max_iter=50,
                         batch_size=128,tol=1e-4).fit(train,train)
    signal=scaler.transform(mels[24:].reshape(-1,200))
    scores["mel_autoencoder"]=np.mean((net.predict(signal)-signal)**2,axis=1).reshape(len(all_items)-24,-1).mean(axis=1)
    return scores,raw,dict(iterations=net.n_iter_,convergence_warning=any(
        issubclass(w.category,ConvergenceWarning) for w in collected))

def metrics(labels,pred,scores):
    labels=np.asarray(labels)
    pred=np.asarray(pred)
    scores=np.asarray(scores)
    return dict(n=len(labels),normal=int((labels==0).sum()),fault=int((labels==1).sum()),
        hits=int(pred[labels==1].sum()),false_alarms=int(pred[labels==0].sum()),
        sensitivity=float(pred[labels==1].mean()),fpr=float(pred[labels==0].mean()),
        auc=float(roc_auc_score(labels,scores)),
        pauc=float(roc_auc_score(labels,scores,max_fpr=.1)),levels=int(len(np.unique(scores))))

def evaluate(source_data,target,rate_kind):
    result={}
    for family,(items,old) in source_data.items():
        scores,raw,ae=model_scores(items,target)
        test=items[48:]
        # Reproduce frozen ranking, calibration threshold and alarm for the audited source fold.
        ref_old=old[old.method=="ELAAF"].set_index("sha").loc[[r["sha256"] for r in test]]
        np.testing.assert_allclose(scores["frozen"][24:40],ref_old.score.to_numpy(),rtol=1e-10,atol=1e-10)
        frozen_threshold=calibration.conformal_cutoff(scores["frozen"][12:24],.1)
        np.testing.assert_array_equal(scores["frozen"][24:40]>frozen_threshold,ref_old.alarm.to_numpy())
        for j,name in enumerate(("H_raw","E_raw")):
            original=old[old.method==name].set_index("sha").loc[[r["sha256"] for r in test]]
            np.testing.assert_allclose(raw[24:40,j],original.score.to_numpy(),rtol=1e-10,atol=1e-10)
        body={"source_replayed":True,"autoencoder":ae,"methods":{}}
        for method,values in scores.items():
            cal=values[12:24]
            threshold=calibration.conformal_cutoff(cal,.1)
            five=calibration.conformal_cutoff(cal,.05)
            if not np.isinf(five):
                raise ValueError("Unexpected finite 5% cutoff")
            all_rows=[]
            all_items=test+target
            for r,score in zip(all_items,values[24:]):
                row={k:v for k,v in r.items() if k!="feature"}
                row["score"]=float(score)
                row["alarm"]=bool(score>threshold)
                row["rpm_estimate_hz"]=float(r["feature"][1])
                all_rows.append(row)
            out={"threshold":float(threshold),"calibration_count":12,"five_percent_threshold":"infinite",
                 "source":metrics([r["truth"] for r in all_rows[:16]],
                                  [r["alarm"] for r in all_rows[:16]],
                                  [r["score"] for r in all_rows[:16]]),
                 "target":metrics([r["truth"] for r in all_rows[16:]],
                                  [r["alarm"] for r in all_rows[16:]],
                                  [r["score"] for r in all_rows[16:]]),
                 "by_phone":{},"by_speed_load":{},"predictions":all_rows}
            targ=all_rows[16:]
            for phone in PHONES:
                g=[r for r in targ if r["phone"]==phone]
                out["by_phone"][phone]=metrics([r["truth"] for r in g],[r["alarm"] for r in g],[r["score"] for r in g])
            for speed in range(1,5):
                for load in (0,1):
                    g=[r for r in targ if r["speed_index"]==speed and r["load_index"]==load]
                    out["by_speed_load"][f"{speed}-{load}"]=metrics(
                        [r["truth"] for r in g],[r["alarm"] for r in g],[r["score"] for r in g])
            body["methods"][method]=out
        result[family]=body
    return result

def main(cache,corpus,out):
    sources=source(corpus)
    models={}
    # The two rate treatments are both frozen in the amendment.
    for rate in ("nominal","reported"):
        target=prepare_target(cache,rate)
        models[rate]=evaluate(sources,target,rate)
    data={"phase":"VIII online","target_count":32,"source_count_per_family":64,
          "target_path":"IM-VACD v2 rigid Samsung B and C",
          "primary_sample_rate":"nominal 44100","sensitivity_sample_rate":"rounded reported rate",
          "environment":{"python":platform.python_version(),"numpy":np.__version__,
                         "scipy":scipy.__version__,"sklearn":sklearn.__version__,
                         "pandas":pd.__version__},"rates":models}
    out.write_text(json.dumps(data,sort_keys=True,separators=(",",":"))+"\n")

if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--target",type=Path,default=Path("private-viii/target"))
    parser.add_argument("--corpus",type=Path,default=Path("Echo-Load-Phase-3-WAV-Corpus.zip"))
    parser.add_argument("--out",type=Path,default=HERE/"results.json")
    a=parser.parse_args()
    main(a.target,a.corpus,a.out)
