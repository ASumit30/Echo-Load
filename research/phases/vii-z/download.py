"""Recover the frozen Phase VII-Y selection into an untracked private cache."""
import csv
from concurrent.futures import ThreadPoolExecutor
from hashlib import sha256
import io
import json
from pathlib import Path
import shutil
import time
import zipfile

import requests
from remotezip import RemoteZip

ROOT = Path(__file__).resolve().parent
CACHE = Path("private-vii-z")
REG = list(csv.DictReader((ROOT.parent / "vii-y/snapshot/registry.csv").open()))
AHU = json.loads((ROOT.parent / "vii-w-online/results_measured.json").read_text())["ahu"]

def valid(path, expected):
    return path.exists() and sha256(path.read_bytes()).hexdigest() == expected

def get_ahu(r):
    rows = AHU["manifest_dm"] + AHU["manifest_pm"]
    a, = [a for a in rows if a["source_path"] == r["path"]]
    p = CACHE / "ahu" / a["filename"]
    if valid(p, r["sha256"]):
        return
    p.parent.mkdir(parents=True, exist_ok=True)
    url = "https://drive.usercontent.google.com/download"
    for attempt in range(4):
        try:
            res = requests.get(url, params={"id":a["drive_id"], "export":"download","confirm":"t"}, timeout=120)
            res.raise_for_status()
            if sha256(res.content).hexdigest() != r["sha256"]:
                raise ValueError("AHU checksum")
            p.write_bytes(res.content)
            return
        except (requests.RequestException, ValueError):
            if attempt == 3:
                raise
            time.sleep(2**attempt)

def get_zip_file(url, dst):
    dst.parent.mkdir(parents=True, exist_ok=True)
    if dst.exists():
        return
    tmp = dst.with_suffix(".partial")
    with requests.get(url,stream=True,timeout=180) as res:
        res.raise_for_status()
        with tmp.open("wb") as f:
            for chunk in res.iter_content(2**20):
                f.write(chunk)
    tmp.replace(dst)

def obtain_fstf():
    path = CACHE/"fstf.zip"
    get_zip_file("https://data.mendeley.com/public-api/zip/n9y9c7xrz3/download/1",path)
    if not valid(path,"6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d"):
        raise ValueError("FSTF archive hash mismatch")

def download_members(dataset, version, rows, folder):
    dst = CACHE/folder
    dst.mkdir(parents=True,exist_ok=True)
    missing = [r for r in rows if not valid(dst/Path(r["path"]).name,r["sha256"])]
    if not missing:
        return
    url = f"https://data.mendeley.com/public-api/zip/{dataset}/download/{version}"
    for attempt in range(5):
        try:
            with requests.Session() as sess:
                with sess.get(url, headers={"Range":"bytes=0-0"},stream=True,timeout=60) as response:
                    response.raise_for_status()
                    if response.status_code != 206:
                        raise ValueError("Range access unavailable")
                    signed = response.url
                with RemoteZip(signed,session=sess,timeout=180) as z:
                    infos = z.infolist()
                    for r in missing:
                        path = dst/Path(r["path"]).name
                        if valid(path,r["sha256"]):
                            continue
                        candidates = [i for i in infos if Path(i.filename).name == path.name]
                        if len(candidates) != 1:
                            raise ValueError("Ambiguous file " + path.name)
                        partial = path.with_suffix(".part")
                        with z.open(candidates[0]) as src, partial.open("wb") as out:
                            shutil.copyfileobj(src,out,2**20)
                        if not valid(partial,r["sha256"]):
                            raise ValueError("Checksum mismatch " + path.name)
                        partial.replace(path)
                        print("verified",folder,path.name,flush=True)
            return
        except Exception as e:
            print("retry",folder,type(e).__name__,attempt+1,flush=True)
            if attempt == 4:
                raise
            time.sleep(2**attempt)

def main():
    selected = [r for r in REG if r["target3"] and r["verification"]=="decoded"]
    ahu = [r for r in selected if r["source"]=="AHU"]
    ott = [r for r in selected if r["source"]=="Ottawa"]
    ids = {"normal":"j99rf8rsrz","inner":"w9d6g35kcy","outer":"g2kzkwnkgw"}
    with ThreadPoolExecutor(max_workers=7) as pool:
        jobs = [pool.submit(obtain_fstf),
                pool.submit(download_members,"y2px5tg92h",5,ott,"ottawa")]
        jobs += [pool.submit(get_ahu,r) for r in ahu]
        jobs += [pool.submit(download_members,code,1,
                 [r for r in selected if r["source"]=="MCAD" and r["target3"]==label],
                 "mcad") for label,code in ids.items()]
        for job in jobs:
            job.result()
    print("all selected recordings recovered",flush=True)

if __name__=="__main__":
    main()
