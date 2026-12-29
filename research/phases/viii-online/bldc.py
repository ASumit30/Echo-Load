"""Evaluate locked Phase VII-K models on the public BLDC WAV archive."""
import argparse
from collections import Counter
from hashlib import sha256
import io
import json
from math import gcd
from pathlib import Path
from zipfile import ZipFile

import numpy as np
from scipy.io import wavfile
from scipy.signal import resample_poly

import benchmark as b

HERE=Path(__file__).resolve().parent

def load_target(archive,metadata):
    catalog=json.loads(metadata.read_text())
    if catalog["doi"]["id"]!="10.17632/j4yr5fmhv4.1" or catalog["version"]!=1:
        raise ValueError("Wrong public dataset version")
    published={r["content_details"]["sha256_hash"]:r for r in catalog["files"]}
    if len(published)!=43:
        raise ValueError("Unexpected catalogue")
    items=[]
    with ZipFile(archive) as z:
        for info in sorted(z.infolist(),key=lambda i:i.filename):
            if not info.filename.endswith(".wav"):
                raise ValueError("Unexpected archive member")
            parts=Path(info.filename).parts
            label,motor,basename=parts[-3:]
            if label not in ("Healthy","Bearing","Propeller") or motor not in ("M1","M2","M3","M4"):
                raise ValueError("Unexpected dataset path")
            raw=z.read(info)
            h=sha256(raw).hexdigest()
            if h not in published or published[h]["filename"]!=basename:
                raise ValueError("Provider checksum mismatch")
            rate,x=wavfile.read(io.BytesIO(raw))
            channel_count=1 if x.ndim==1 else x.shape[1]
            if x.ndim==2:
                x=x[:,0]
            if x.ndim!=1 or len(x)<2*rate or rate<4000:
                raise ValueError("Invalid WAV format")
            dtype=x.dtype
            if np.issubdtype(dtype,np.signedinteger):
                values=x.astype(float)/float(2**(8*dtype.itemsize-1))
            elif np.issubdtype(dtype,np.floating):
                values=x.astype(float)
            else:
                raise ValueError("Unexpected PCM type")
            if not np.isfinite(values).all():
                raise ValueError("Nonfinite waveform")
            start=(len(values)-2*rate)//2
            g=gcd(rate,16000)
            center=resample_poly(values[start:start+2*rate],16000//g,rate//g)
            if len(center)!=32000:
                raise ValueError("Invalid resampling result")
            clipped=int(np.sum((center< -1)|(center>32767/32768)))
            pcm=np.rint(np.clip(center,-1,32767/32768)*32768).astype(np.int16)
            padded=np.zeros(160000,dtype=np.int16)
            padded[64000:96000]=pcm
            buf=io.BytesIO()
            wavfile.write(buf,16000,padded)
            items.append(dict(name=info.filename,sha256=h,id=published[h]["id"],
                condition=label,motor=motor,speed=Path(basename).stem,
                truth=int(label!="Healthy"),fs=int(rate),samples=int(len(values)),
                channels=int(channel_count),dtype=str(dtype),clipped_samples=clipped,
                feature=b.bench.extract(buf.getvalue())))
    if Counter(r["condition"] for r in items)!={"Healthy":22,"Bearing":7,"Propeller":14}:
        raise ValueError("Unexpected BLDC cohort")
    if len({r["sha256"] for r in items})!=43:
        raise ValueError("Duplicated BLDC recordings")
    return items

def run(corpus,archive,metadata):
    source=b.source(corpus)
    target=load_target(archive,metadata)
    prior=json.loads((HERE/"results.json").read_text())
    output={"phase":"VIII online BLDC","n":43,
            "source_archive_sha256":sha256(archive.read_bytes()).hexdigest(),
            "classes":{"Healthy":22,"Bearing":7,"Propeller":14},"models":{}}
    for family,(items,_) in source.items():
        values,_,ae=b.model_scores(items,target)
        model={"autoencoder":ae,"methods":{}}
        for method,scores in values.items():
            original=prior["rates"]["nominal"][family]["methods"][method]
            threshold=b.calibration.conformal_cutoff(scores[12:24],.1)
            if not np.isclose(threshold,original["threshold"],rtol=0,atol=1e-12):
                raise ValueError("Frozen source threshold changed")
            for old,new in zip(original["predictions"][:16],scores[24:40]):
                if not np.isclose(old["score"],new,rtol=1e-10,atol=1e-10):
                    raise ValueError("Frozen source predictions changed")
            predictions=[]
            for r,value in zip(target,scores[40:]):
                data={k:v for k,v in r.items() if k!="feature"}
                data["score"]=float(value)
                data["alarm"]=bool(value>threshold)
                data["rpm_estimate_hz"]=float(r["feature"][1])
                predictions.append(data)
            healthy=[r for r in predictions if r["condition"]=="Healthy"]
            by={}
            for kind in ("Bearing","Propeller"):
                rows=healthy+[r for r in predictions if r["condition"]==kind]
                by[kind]=b.metrics([r["truth"] for r in rows],[r["alarm"] for r in rows],
                                   [r["score"] for r in rows])
            ref={(r["motor"],r["speed"]):r for r in healthy}
            pairs=[]
            for f in (r for r in predictions if r["condition"]=="Propeller"):
                key=(f["motor"],f["speed"])
                if key not in ref:
                    raise ValueError("Missing matched healthy reference")
                h=ref[key]
                pairs.append(dict(motor=key[0],speed=key[1],healthy_sha256=h["sha256"],
                    fault_sha256=f["sha256"],healthy_score=h["score"],fault_score=f["score"],
                    healthy_alarm=h["alarm"],fault_alarm=f["alarm"]))
            if len(pairs)!=14 or len({(r["motor"],r["speed"]) for r in pairs})!=14:
                raise ValueError("Unexpected paired set")
            model["methods"][method]={"threshold":float(threshold),"comparisons":by,
                "pairs":pairs,"pair_higher":sum(p["fault_score"]>p["healthy_score"] for p in pairs),
                "pair_tied":sum(p["fault_score"]==p["healthy_score"] for p in pairs),
                "pairs_normal_to_alarm":sum(not p["healthy_alarm"] and p["fault_alarm"] for p in pairs),
                "predictions":predictions}
        output["models"][family]=model
    return output

if __name__=="__main__":
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--corpus",type=Path,default=Path("Echo-Load-Phase-3-WAV-Corpus.zip"))
    ap.add_argument("--archive",type=Path,default=Path("private-viii/bldc.zip"))
    ap.add_argument("--metadata",type=Path,default=Path("private-viii/bldc_metadata.json"))
    ap.add_argument("--out",type=Path,default=HERE/"bldc_results.json")
    args=ap.parse_args()
    args.out.write_text(json.dumps(run(args.corpus,args.archive,args.metadata),sort_keys=True,separators=(",",":"))+"\n")
