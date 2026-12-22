"""MCAD v1 inventory and fixed first-segment sample. Keep the cache outside Git."""
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor
import argparse
from hashlib import file_digest
from itertools import product
import json
import shutil
import time

import requests
from remotezip import RemoteZip, RemoteIOError

DATA = {'j99rf8rsrz':('nm','healthy','none'), 'w9d6g35kcy':('Ids','inner','pitting'),
        'g2kzkwnkgw':('Ods','outer','pitting'), 'jvv7p4wfgv':('lc','cage','fracture'),
        'bbvhrygxjz':('IOds','inner+outer','pitting')}
BASE = 'https://data.mendeley.com/public-api/'
HERE = Path(__file__).resolve().parent


def digest(p):
    with p.open('rb') as f:
        return file_digest(f,'sha256').hexdigest()


def catalog(cache, key):
    prefix,element,mechanism = DATA[key]
    path = cache/(key+'.json')
    if not path.exists():
        r = requests.get(BASE+'datasets/'+key,timeout=60)
        r.raise_for_status()
        path.write_text(json.dumps(r.json()))
    m = json.loads(path.read_text())
    if m['doi']['id'] != f'10.17632/{key}.1' or m['version'] != 1 or len(m['files']) != 45:
        raise ValueError('Unexpected version or count')
    files = {r['filename']:r['content_details'] for r in m['files']}
    for rpm,load,chunk in product((1000,800,1200),(0,15,30),range(1,6)):
        name = f"{prefix}{rpm}r-{load}{'%' if load else ''}-32Khz.{chunk}.bkc"
        d = files[name]
        if not 235940000 <= d['size'] <= 235950000:
            raise ValueError(name)
        yield dict(dataset=key,filename=name,rpm=rpm,load=load,chunk=chunk,
                   element=element,mechanism=mechanism,bytes=d['size'],sha256=d['sha256_hash'])


def fetch(cache,key):
    items = [r for r in catalog(cache,key) if r['chunk']==1]
    for attempt in range(3):
        try:
            needed = []
            for row in items:
                p = cache/row['filename']
                if not p.exists():
                    needed.append(row)
                elif digest(p)!=row['sha256']:
                    raise ValueError('Cache hash mismatch: '+p.name)
            if not needed:
                return
            with requests.Session() as s:
                with s.get(BASE+'zip/'+key+'/download/1',headers={'Range':'bytes=0-0'},
                           stream=True,timeout=60) as r:
                    if r.status_code!=206:
                        raise IOError('Range access unavailable')
                    link = r.url
                with RemoteZip(link,session=s,timeout=180) as z:
                    for row in needed:
                        name = row['filename']
                        entry, = [a for a in z.infolist() if Path(a.filename).name==name]
                        if entry.file_size != row['bytes']:
                            raise ValueError('Member size mismatch')
                        temp = cache/(name+'.partial')
                        with z.open(entry) as src, temp.open('wb') as dst:
                            shutil.copyfileobj(src,dst,2**20)
                        if digest(temp)!=row['sha256']:
                            raise ValueError('Member checksum mismatch')
                        temp.replace(cache/name)
                        print('Verified',name,flush=True)
            return
        except (IOError,requests.RequestException,RemoteIOError) as err:
            print(key, type(err).__name__, 'attempt',attempt+1,flush=True)
            if attempt==2:
                raise
            time.sleep(3*(attempt+1))


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('cache',type=Path)
    ap.add_argument('--jobs',type=int,choices=range(1,6),default=3)
    args = ap.parse_args()
    cache = args.cache/'mcad'
    cache.mkdir(parents=True,exist_ok=True)
    with ThreadPoolExecutor(args.jobs) as pool:
        list(pool.map(lambda k:fetch(cache,k),DATA))
