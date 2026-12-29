"""Stream the provider's nested journal archive into the private cache."""
from hashlib import sha256
from pathlib import Path

import requests
from remotezip import RemoteZip

URL="https://data.mendeley.com/public-api/zip/x2hrn4vfrt/download/1"
EXPECTED_SIZE=6839552868
EXPECTED_SHA="487a8564a2e9ad5c8ff49404d28981db61009b3cd270213fb66eb046d098e793"

def digest(path):
    h=sha256()
    with path.open("rb") as f:
        while part:=f.read(4*1024*1024):
            h.update(part)
    return h.hexdigest()

def main():
    root=Path("private-viii")
    root.mkdir(parents=True,exist_ok=True)
    path=root/"journal-data.zip"
    if path.exists():
        if path.stat().st_size!=EXPECTED_SIZE or digest(path)!=EXPECTED_SHA:
            raise ValueError("Existing journal archive mismatch")
        print("verified existing archive")
        return
    tmp=root/"journal-data.partial"
    with requests.Session() as session:
        with session.get(URL,headers={"Range":"bytes=0-0"},stream=True,timeout=90) as r:
            r.raise_for_status()
            if r.status_code!=206:
                raise ValueError("Range unsupported")
            signed=r.url
        with RemoteZip(signed,session=session,timeout=180) as z:
            info,=z.infolist()
            if Path(info.filename).name!="data.zip" or info.file_size!=EXPECTED_SIZE:
                raise ValueError("Unexpected dataset archive")
            h=sha256()
            count=0
            with z.open(info) as f,tmp.open("wb") as out:
                while part:=f.read(4*1024*1024):
                    h.update(part)
                    out.write(part)
                    count+=len(part)
            if count!=EXPECTED_SIZE or h.hexdigest()!=EXPECTED_SHA:
                raise ValueError("Journal archive checksum mismatch")
    tmp.replace(path)
    print("verified journal dataset archive",count)

if __name__=="__main__":
    main()
