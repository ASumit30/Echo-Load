"""Retrieve fixed IM-VACD v2 files, validating against the VII-Y reserve."""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import shutil
import time
import zlib

import requests
from remotezip import RemoteZip

ROOT=Path(__file__).resolve().parent
URL="https://data.mendeley.com/public-api/zip/yc8yhg5xjd/download/2"
RESERVE=ROOT.parent/"vii-y/snapshot/reserve.csv"
RESERVE_SHA="50658177579bfc384019f5e160c1a103dff4fc9687ded25e8201ea4b916c6bc7"
LOCK_SHA="f7a24669e6fcd0aa2b1887a378787819c6ff353bb3bf47c940ea4fff7fdbaddf"
PHONES={"B":"2_Samsung_Galaxy_S6","C":"3_Samsung_Galaxy_A50"}

def locked():
    path=ROOT/"target_lock.csv"
    if hashlib.sha256(path.read_bytes()).hexdigest()!=LOCK_SHA:
        raise ValueError("Target lock mismatch")
    with path.open(newline="") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=32 or len({r["sha256"] for r in rows})!=32:
        raise ValueError("Target lock invalid")
    return {r["name"]:r for r in rows}

def catalog():
    raw=RESERVE.read_bytes()
    if hashlib.sha256(raw).hexdigest()!=RESERVE_SHA:
        raise ValueError("Reserve differs from VII-Y")
    with RESERVE.open(newline="") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=256:
        raise ValueError("Incomplete provider reserve")
    return rows

def acquire_one(cache, phone):
    reserve=catalog()
    lock=locked()
    for attempt in range(4):
        try:
            with requests.Session() as session:
                with session.get(URL,headers={"Range":"bytes=0-0"},stream=True,timeout=90) as r:
                    r.raise_for_status()
                    if r.status_code!=206:
                        raise ValueError("Source does not support byte ranges")
                    signed=r.url
                with RemoteZip(signed,session=session,timeout=180) as archive:
                    pool=archive.infolist()
                    for cls in ("H-H","F-B"):
                        for speed in range(1,5):
                            for load in (0,1):
                                name=f"{phone}-{cls}-{speed}-{load}.csv"
                                prefix=("1_Unloaded" if load==0 else "2_Loaded")
                                selected=[i for i in pool if
                                    "/2_Rigid_Mounting_10_seconds/"+prefix+"/"+PHONES[phone]+"/"+name
                                    in i.filename]
                                if len(selected)!=1:
                                    raise ValueError("Ambiguous target file: "+name)
                                rows=[r for r in reserve if r["filename"]==name]
                                if len(rows)<1:
                                    raise ValueError("Not in frozen reserve")
                                path=cache/phone/(name)
                                path.parent.mkdir(parents=True,exist_ok=True)
                                if not path.exists():
                                    tmp=path.with_suffix(".partial")
                                    with archive.open(selected[0]) as src, tmp.open("wb") as out:
                                        shutil.copyfileobj(src,out,1024*1024)
                                    digest=hashlib.sha256(tmp.read_bytes()).hexdigest()
                                    if not any(r["sha256"]==digest for r in rows):
                                        raise ValueError("Original data hash mismatch: "+name)
                                    tmp.replace(path)
                                digest=hashlib.sha256(path.read_bytes()).hexdigest()
                                match=[r for r in rows if r["sha256"]==digest]
                                raw=path.read_bytes()
                                if (len(match)!=1 or digest!=lock[name]["sha256"] or
                                        match[0]["id"]!=lock[name]["id"] or
                                        len(raw)!=selected[0].file_size or
                                        zlib.crc32(raw)!=selected[0].CRC):
                                    raise ValueError("Frozen reserve mismatch: "+name)
                                print("verified",phone,name,match[0]["id"],flush=True)
            return
        except (requests.RequestException,OSError) as exc:
            if attempt==3:
                raise
            print("retry",phone,type(exc).__name__,flush=True)
            time.sleep(2**attempt)

if __name__=="__main__":
    cache=Path("private-viii/target")
    with ThreadPoolExecutor(max_workers=2) as executor:
        list(executor.map(lambda p:acquire_one(cache,p),PHONES))
