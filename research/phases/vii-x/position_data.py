"""Retrieve only the selected public MAFAULDA archive members. Cache privately."""
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from hashlib import sha256
import argparse
import json
import requests
from remotezip import RemoteZip

ROOT = 'https://www02.smt.ufrj.br/~offshore/mfs/database/mafaulda/'
POSITIONS = ('underhang', 'overhang')
ELEMENTS = ('ball_fault', 'outer_race')
BINS = tuple(range(900, 3001, 300))


def choose(names, side):
    for group in ELEMENTS:
        pool = [(float(Path(n).stem)*60, n) for n in names
                if n.startswith(f'{side}/{group}/0g/') and n.endswith('.csv')]
        for rpm in BINS:
            speed, name = min(pool, key=lambda a: (abs(a[0]-rpm), a[1]))
            if abs(speed-rpm) > 150:
                raise ValueError(name)
            yield dict(position=side, element=group, bin=rpm, rpm=speed, name=name)


def fetch(cache, side, parity):
    with requests.Session() as sess, RemoteZip(ROOT+side+'.zip', session=sess, timeout=100) as z:
        result = []
        for r in list(choose(z.namelist(), side))[parity::2]:
            p = cache/r['name']
            p.parent.mkdir(parents=True, exist_ok=True)
            raw = p.read_bytes() if p.exists() else z.read(r['name'])
            if not p.exists():
                p.write_bytes(raw)
            result.append(dict(**r, sha256=sha256(raw).hexdigest()))
            print(r['name'], len(raw), flush=True)
        return result


if __name__ == '__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache', type=Path)
    args = ap.parse_args()
    with ThreadPoolExecutor(4) as pool:
        tasks = [pool.submit(fetch, args.cache, s, i) for s in POSITIONS for i in (0,1)]
        rows = sorted([r for t in tasks for r in t.result()], key=lambda r:r['name'])
    out = args.cache/'position_manifest.json'
    out.write_text(json.dumps(rows, indent=2)+'\n')
    reference = Path(__file__).with_name('position_manifest.json')
    if reference.is_file() and rows != json.loads(reference.read_text()):
        raise ValueError('Downloaded data do not match the published manifest')
