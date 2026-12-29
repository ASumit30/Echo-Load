"""Retrieve the prespecified additional IM-VACD rigid-mount fault conditions."""
from concurrent.futures import ThreadPoolExecutor
import csv
import hashlib
from pathlib import Path
import shutil
import time
import zlib

import requests
from remotezip import RemoteZip
from acquire import URL,PHONES,catalog

FAULTS=("R-U","R-M","S-W","V-U","B-R","K-A")
LOCK=Path(__file__).resolve().parent/"extension_lock.csv"
LOCK_SHA="0ae25b42ec07885f11c01f1c07e34f95a73420b3d648f4958d893d9c2bc13fbe"

def locked():
    if hashlib.sha256(LOCK.read_bytes()).hexdigest()!=LOCK_SHA:
        raise ValueError("Extension lock mismatch")
    with LOCK.open(newline="") as f:
        rows=list(csv.DictReader(f))
    if len(rows)!=96 or len({r["sha256"] for r in rows})!=96:
        raise ValueError("Invalid extension lock")
    return {r["name"]:r for r in rows}

def download_batch(args):
    phone,classes=args
    reserve=catalog()
    lock=locked()
    root=Path("private-viii/target")/phone
    root.mkdir(parents=True,exist_ok=True)
    for attempt in range(4):
        try:
            with requests.Session() as sess:
                with sess.get(URL,headers={"Range":"bytes=0-0"},stream=True,timeout=90) as r:
                    r.raise_for_status()
                    if r.status_code!=206:
                        raise ValueError("Range unsupported")
                    url=r.url
                with RemoteZip(url,session=sess,timeout=180) as archive:
                    pool=archive.infolist()
                    for cls in classes:
                        for speed in range(1,5):
                            for load in (0,1):
                                name=f"{phone}-{cls}-{speed}-{load}.csv"
                                folder="1_Unloaded" if load==0 else "2_Loaded"
                                suffix="/2_Rigid_Mounting_10_seconds/"+folder+"/"+PHONES[phone]+"/"+name
                                members=[i for i in pool if i.filename.endswith(suffix)]
                                rows=[r for r in reserve if r["filename"]==name]
                                if len(members)!=1 or not rows:
                                    raise ValueError("Ambiguous selected member "+name)
                                path=root/name
                                if not path.exists():
                                    temp=path.with_suffix(".partial")
                                    with archive.open(members[0]) as f,temp.open("wb") as out:
                                        shutil.copyfileobj(f,out,1024*1024)
                                    raw=temp.read_bytes()
                                    digest=hashlib.sha256(raw).hexdigest()
                                    if (digest!=lock[name]["sha256"] or len(raw)!=members[0].file_size or
                                            zlib.crc32(raw)!=members[0].CRC or
                                            not any(r["sha256"]==digest for r in rows)):
                                        raise ValueError("Checksum mismatch "+name)
                                    temp.replace(path)
                                raw=path.read_bytes()
                                digest=hashlib.sha256(raw).hexdigest()
                                match=[r for r in rows if r["sha256"]==digest]
                                if (len(match)!=1 or digest!=lock[name]["sha256"] or
                                        match[0]["id"]!=lock[name]["id"] or len(raw)!=members[0].file_size or
                                        zlib.crc32(raw)!=members[0].CRC):
                                    raise ValueError("Cache mismatch "+name)
                                print("verified",name,match[0]["id"],flush=True)
            return
        except (requests.RequestException,OSError) as exc:
            if attempt==3:
                raise
            print("retry",phone,type(exc).__name__,flush=True)
            time.sleep(2**attempt)

if __name__=="__main__":
    groups=[(p,FAULTS[i:i+3]) for p in PHONES for i in (0,3)]
    with ThreadPoolExecutor(max_workers=4) as pool:
        list(pool.map(download_batch,groups))
