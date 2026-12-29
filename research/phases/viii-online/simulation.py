"""Deterministic synthetic stress tests, not real-machine evidence."""
import csv
import json
from pathlib import Path

import numpy as np
from scipy import signal
from sklearn.metrics import roc_auc_score

from frozen import load_bench, load_calibration
HERE=Path(__file__).resolve().parent
bench=load_bench()
calibration=load_calibration()
FS=4096
N=FS*2
METHODS=("frozen","extended_rank","robust_log","fft_knn","feature_knn")
SCENARIOS=("matched_speed","shifted_speed","unknown_impacts")

def waveform(rng,low,high,fault=None):
    t=np.arange(N)/FS
    fr=float(rng.uniform(low,high))
    amp=float(rng.uniform(.15,.30))
    phase=rng.uniform(0,2*np.pi,3)
    x=(amp*np.sin(2*np.pi*fr*t+phase[0])
       +amp*rng.uniform(.10,.30)*np.sin(4*np.pi*fr*t+phase[1])
       +rng.uniform(.002,.015)*np.sin(2*np.pi*900*t+phase[2])
       +rng.normal(0,.04,N))
    if fault=="periodic":
        period=FS/(4*fr)
        ticks=np.arange(rng.uniform(0,period),N,period,dtype=int)
        ticks=ticks[ticks<N]
        spikes=np.zeros(N)
        spikes[ticks]=rng.uniform(.12,.22,len(ticks))
        k=np.arange(72)/FS
        kernel=np.exp(-k/.008)*np.sin(2*np.pi*900*k)
        x+=signal.fftconvolve(spikes,kernel,mode="full")[:N]
    elif fault=="impacts":
        count=12
        ticks=rng.choice(np.arange(8,N-8),count,replace=False)
        spikes=np.zeros(N)
        spikes[ticks]=rng.normal(0,.30,count)
        x+=spikes
    elif fault is not None:
        raise ValueError("Unknown synthetic fault")
    return x,fr

def features(x):
    v,estimated=bench.specialist(x)
    fft=np.log(signal.welch(x,FS,nperseg=1024)[1]+1e-16)
    if not np.isfinite(v).all() or not np.isfinite(fft).all():
        raise ValueError("Nonfinite synthetic features")
    return v,fft,float(estimated)

def scores(v,fft,fit=24,norm=12):
    total=fit+norm
    raw=np.column_stack([bench.knn(v[:,:5],fit),bench.knn(v[:,5:],fit)])
    reference=raw[:norm]
    result={}
    for name,fn in (("frozen",calibration.frozen),("extended_rank",calibration.extended_rank),
                    ("robust_log",calibration.robust_log)):
        result[name]=np.column_stack([fn(reference[:,j],raw[:,j]) for j in range(2)]).max(axis=1)
    result["fft_knn"]=bench.knn(fft,fit)
    result["feature_knn"]=bench.knn(v,fit)
    return result

def run():
    records=[]
    for rep in range(8):
        rng=np.random.default_rng(rep)
        fit=[features(waveform(rng,32,38)[0]) for _ in range(24)]
        norm=[features(waveform(rng,32,38)[0]) for _ in range(12)]
        cal=[features(waveform(rng,32,38)[0]) for _ in range(12)]
        for scenario in SCENARIOS:
            lo,hi=(18,24) if scenario=="shifted_speed" else (32,38)
            normal=[features(waveform(rng,lo,hi)[0]) for _ in range(40)]
            typ="impacts" if scenario=="unknown_impacts" else "periodic"
            bad=[features(waveform(rng,lo,hi,typ)[0]) for _ in range(40)]
            items=fit+norm+cal+normal+bad
            v=np.stack([x[0] for x in items])
            fft=np.stack([x[1] for x in items])
            estimated=np.array([x[2] for x in normal+bad])
            y=np.r_[np.zeros(40,dtype=int),np.ones(40,dtype=int)]
            for method,s in scores(v,fft).items():
                cal_scores=s[12:24]
                test=s[24:]
                threshold=calibration.conformal_cutoff(cal_scores,.1)
                p=calibration.p_values(cal_scores,test)
                alarms=p<=.1
                if not np.array_equal(alarms,test>threshold):
                    raise AssertionError("Conformal threshold mismatch")
                records.append(dict(repetition=rep,scenario=scenario,method=method,
                    threshold=float(threshold),auc=float(roc_auc_score(y,test)),
                    pauc=float(roc_auc_score(y,test,max_fpr=.1)),
                    true_positives=int(alarms[40:].sum()),false_positives=int(alarms[:40].sum()),
                    normal=40,fault=40,levels=int(len(np.unique(test))),
                    rpm_boundary=int(((estimated<=29.0001)|(estimated>=40.8999)).sum())))
    return records

if __name__=="__main__":
    out=HERE/"simulation_results.json"
    out.write_text(json.dumps({"seeds":list(range(8)),"rows":run()},sort_keys=True,indent=2)+"\n")
