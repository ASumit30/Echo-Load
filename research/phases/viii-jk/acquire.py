"""Fetch the publisher's acoustic.zip without downloading the entire dataset."""
import argparse
import hashlib
from pathlib import Path
import shutil
import tempfile

import requests
from remotezip import RemoteZip

DATASET = "ztmf3m7h5x"
VERSION = 6
SHA = "5dd1371ccec00729498e2d151df13593f6400fdced8895481ff6a8a945a5962f"
SIZE = 47205730


def sha_file(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def acquire(out):
    if out.exists():
        if out.stat().st_size != SIZE or sha_file(out) != SHA:
            raise ValueError("Existing file does not match the publisher checksum")
        print("Already verified:", out)
        return
    metadata = requests.get(f"https://data.mendeley.com/public-api/datasets/{DATASET}", timeout=60)
    metadata.raise_for_status()
    metadata = metadata.json()
    match = [f for f in metadata["files"] if f["filename"] == "acoustic.zip"]
    if metadata["version"] != VERSION or len(match) != 1:
        raise ValueError("Publisher version or file list changed; stop and inspect")
    if (match[0]["content_details"]["sha256_hash"] != SHA or
            match[0]["content_details"]["size"] != SIZE):
        raise ValueError("Publisher checksum or size changed; stop and inspect")
    url = f"https://data.mendeley.com/public-api/zip/{DATASET}/download/{VERSION}"
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=out.parent) as tmp:
        partial = Path(tmp) / "acoustic.zip"
        with RemoteZip(url) as z:
            matches = [i for i in z.infolist() if i.filename.endswith("/acoustic.zip")]
            if len(matches) != 1 or matches[0].file_size != SIZE:
                raise ValueError("Publisher ZIP member changed; stop and inspect")
            with z.open(matches[0]) as source, partial.open("wb") as dest:
                shutil.copyfileobj(source, dest, length=1024 * 1024)
        if partial.stat().st_size != SIZE or sha_file(partial) != SHA:
            raise ValueError("Downloaded bytes do not match publisher checksum")
        partial.replace(out)
    print("Downloaded and verified:", out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--out", type=Path, default=Path("private-jk/kaist-acoustic.zip"))
    acquire(parser.parse_args().out)
