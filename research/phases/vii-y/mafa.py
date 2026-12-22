"""Combine VII-U/X by original path and hash. Download only missing MAFAULDA rows."""
import argparse
import json
from pathlib import Path
from hashlib import sha256
from remotezip import RemoteZip
from acquire import HERE, digest

URL='https://www02.smt.ufrj.br/~offshore/mfs/database/mafaulda/'


def manifest():
    combined = {}
    source = json.loads((HERE.parent/'vii-u/results_measured.json').read_text())
    for r in source['target']['manifest']:
        combined[r['path']] = (r['sha256'],'U')
    for r in json.loads((HERE.parent/'vii-x/position_manifest.json').read_text()):
        key = r['name']
        if key in combined and combined[key][0]!=r['sha256']:
            raise ValueError('Conflicting metadata')
        combined[key] = (r['sha256'],'U+X' if key in combined else 'X')
    if len(combined)!=48:
        raise ValueError('Unexpected U/X intersection')
    return combined


def fill(cache):
    data = manifest()
    for group in ('normal','underhang','overhang'):
        missing = []
        for name,(expected,_) in data.items():
            if name.split('/')[0]!=group:
                continue
            path = cache/name
            if not path.exists():
                missing.append(name)
            elif digest(path)!=expected:
                raise ValueError(name)
        if missing:
            with RemoteZip(URL+group+'.zip', timeout=120) as z:
                for name in missing:
                    raw = z.read(name)
                    if sha256(raw).hexdigest()!=data[name][0]:
                        raise ValueError(name)
                    path = cache/name
                    path.parent.mkdir(exist_ok=True,parents=True)
                    path.write_bytes(raw)
                    print(name,flush=True)


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    fill(ap.parse_args().cache)
