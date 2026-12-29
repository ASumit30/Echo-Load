"""Exploratory fixed-gain journal-bearing and recorded-RPM comparison."""
import argparse
from hashlib import file_digest,sha256
import io
import json
from pathlib import Path
import tempfile
from zipfile import ZipFile

import numpy as np
from nptdms import TdmsFile
from scipy.io import wavfile
from scipy.signal import resample_poly

import benchmark as b

HERE=Path(__file__).resolve().parent
SHA="487a8564a2e9ad5c8ff49404d28981db61009b3cd270213fb66eb046d098e793"
CONDITIONS=("Normal","0p05","0p10","0p15","0p20")
SPEEDS=("Speed7","Speed10")
CHANNELS=("cDAQ1Mod1/ai2","cDAQ1Mod1/ai3")
RPM_CHANNEL="cDAQ1Mod4/ai3"
RATE=25600
GAIN=.1

def hash_file(path):
    with path.open("rb") as f:
        return file_digest(f,"sha256").hexdigest()

def read_window(ch,start=None):
    if (not np.isclose(float(ch.properties.get("wf_increment",0)),1/RATE,rtol=1e-8) or
            len(ch)<2*RATE):
        raise ValueError("Unsupported sample rate or duration: "+ch.name)
    if start is None:
        start=(len(ch)-2*RATE)//2
    if start<0 or start+2*RATE>len(ch):
        raise ValueError("Window falls outside channel: "+ch.name)
    y=np.asarray(ch[start:start+2*RATE],dtype=np.float64)
    if y.shape!=(2*RATE,) or not np.isfinite(y).all():
        raise ValueError("Invalid channel")
    return y

def windows(path,condition,speed,member_sha):
    out=[]
    with TdmsFile.open(path) as data:
        group=data["Log"]
        rpm=group[RPM_CHANNEL]
        if rpm.properties.get("unit_string")!="RPM":
            raise ValueError("RPM metadata mismatch")
        for name in CHANNELS:
            ch=group[name]
            if (ch.properties.get("unit_string")!="Pa" or
                    ch.properties.get("DAC~Channel~Type")!="SoundPressure"):
                raise ValueError("Not a sound-pressure channel: "+name)
            if abs(len(ch)-len(rpm))>RATE:
                raise ValueError("RPM and sound durations differ")
            start=(len(ch)-2*RATE)//2
            start_audio=np.datetime64(ch.properties["wf_start_time"],"ns")
            start_rpm=np.datetime64(rpm.properties["wf_start_time"],"ns")
            offset=float((start_audio-start_rpm)/np.timedelta64(1,"s"))
            rpm_start=start+round(offset*RATE)
            a=read_window(ch,start)
            ref=read_window(rpm,rpm_start)
            mean=float(np.mean(ref))
            if not 100<mean<10000:
                raise ValueError("Unusable RPM channel")
            x=resample_poly(a*GAIN,5,8)
            if len(x)!=32000:
                raise ValueError("Unexpected output length")
            clipped=int(np.sum((x< -1)|(x>32767/32768)))
            pcm=np.rint(np.clip(x,-1,32767/32768)*32768).astype(np.int16)
            buf=np.zeros(160000,dtype=np.int16)
            buf[64000:96000]=pcm
            stream=io.BytesIO()
            wavfile.write(stream,16000,buf)
            feat=b.bench.extract(stream.getvalue())
            est=float(feat[1]*60)
            out.append(dict(filename=path.name,condition=condition,speed=speed,
                label_provisional=int(condition!="Normal"),channel=name,member_sha256=member_sha,
                samples=len(ch),rate=RATE,gain=GAIN,clipped_samples=clipped,
                window_pcm_sha256=sha256(pcm.tobytes()).hexdigest(),
                reference_rpm=mean,reference_rpm_std=float(np.std(ref)),
                estimated_rpm=est,error_percent=float(100*(est-mean)/mean),feature=feat))
    return out

def run(corpus,archive,cache):
    if hash_file(archive)!=SHA:
        raise ValueError("Journal archive SHA-256 mismatch")
    src=b.source(corpus)
    prior=json.loads((HERE/"results.json").read_text())
    targets=[]
    cache.mkdir(parents=True,exist_ok=True)
    with ZipFile(archive) as z,tempfile.TemporaryDirectory(prefix="journal-",dir=cache) as d:
        expected={f"{condition}_{speed}.tdms" for condition in CONDITIONS for speed in SPEEDS}
        if not expected.issubset(z.namelist()):
            raise ValueError("Missing selected originals")
        for condition in CONDITIONS:
            for speed in SPEEDS:
                name=f"{condition}_{speed}.tdms"
                temp=Path(d)/name
                hasher=sha256()
                with z.open(name) as f,temp.open("wb") as out:
                    while block:=f.read(4*1024*1024):
                        hasher.update(block)
                        out.write(block)
                targets.extend(windows(temp,condition,speed,hasher.hexdigest()))
                temp.unlink()
                print("verified and extracted features",name,flush=True)
    if len(targets)!=20:
        raise ValueError("Incomplete journal sample")
    output={"phase":"VIII journal exploratory","archive_sha256":SHA,"original_files":10,
            "audio_windows":20,"normal_files":2,"provisional_fault_files":8,"gain_pcm_per_pa":GAIN,
            "models":{}}
    for family,(items,_) in src.items():
        scores,_,ae=b.model_scores(items,targets)
        body={"autoencoder":ae,"methods":{}}
        for method,values in scores.items():
            previous=prior["rates"]["nominal"][family]["methods"][method]
            threshold=b.calibration.conformal_cutoff(values[12:24],.1)
            if not np.isclose(threshold,previous["threshold"],rtol=0,atol=1e-12):
                raise ValueError("Source threshold changed")
            for p,v in zip(previous["predictions"][:16],values[24:40]):
                if not np.isclose(p["score"],v,rtol=1e-10,atol=1e-10):
                    raise ValueError("Source prediction changed")
            preds=[]
            for r,v in zip(targets,values[40:]):
                row={k:x for k,x in r.items() if k!="feature"}
                row["score"]=float(v)
                row["alarm"]=bool(v>threshold)
                preds.append(row)
            per_channel={}
            for ch in CHANNELS:
                subset=[r for r in preds if r["channel"]==ch]
                per_channel[ch]=b.metrics([r["label_provisional"] for r in subset],
                                          [r["alarm"] for r in subset],[r["score"] for r in subset])
            body["methods"][method]={"threshold":float(threshold),"by_channel":per_channel,
                                     "predictions":preds}
        output["models"][family]=body
    return output

if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--corpus",type=Path,default=Path("Echo-Load-Phase-3-WAV-Corpus.zip"))
    p.add_argument("--archive",type=Path,default=Path("private-viii/journal-data.zip"))
    p.add_argument("--cache",type=Path,default=Path("private-viii"))
    p.add_argument("--out",type=Path,default=HERE/"journal_results.json")
    a=p.parse_args()
    a.out.write_text(json.dumps(run(a.corpus,a.archive,a.cache),sort_keys=True,separators=(",",":"))+"\n")
