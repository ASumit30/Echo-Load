"""Post-hoc 3-class transfer vs same-rig specimen holdout on identical AHU targets."""
import argparse
from collections import Counter
from hashlib import sha256
import json
from pathlib import Path
import sys
from unittest.mock import patch
import zipfile

import numpy as np
import remotezip
import requests

HERE = Path(__file__).resolve().parent
W = HERE.parent/'vii-w-online'
sys.path.insert(0,str(W))
if sha256((W/'run_ahu.py').read_bytes()).hexdigest() != '2a4c58e156f1d706eae7539bd4c4369ed5df8923cd08c22b1275104691a4c036':
    raise ValueError('VII-W/Online changed')
import run_ahu as w


def manifest():
    m = json.loads((W/'results_measured.json').read_text())
    if w.sha256(json.dumps(m,sort_keys=True,separators=(',',':')).encode()) != w.REFERENCE_SHA256:
        raise ValueError('Manifest changed')
    return m


def acquire(path, url, expected=None):
    if not path.exists():
        temp = path.with_suffix('.tmp')
        with requests.get(url,stream=True,timeout=180) as r:
            r.raise_for_status()
            with temp.open('wb') as out:
                for b in r.iter_content(1024*1024):
                    out.write(b)
        with temp.open('rb') as f:
            from hashlib import file_digest
            if expected and file_digest(f,'sha256').hexdigest() != expected:
                raise ValueError('Download checksum mismatch: '+path.name)
        temp.replace(path)


def sources(cache):
    s = w.load_pinned_source(HERE.parent/'vii-s/run_cross_lab.py')
    acquire(cache/'fstf.zip',s.FSTF_URL,s.FSTF_SHA256)
    acquire(cache/'ott.json',s.OTTAWA_METADATA)
    acquire(cache/'ott.zip',s.OTTAWA_URL)
    # Adapt only the I/O to cached bytes. The original loader checks DOI,
    # version, hashes, channel, label logic and original archive ordering.
    class Metadata:
        def get(self,url,**kwargs):
            if url != s.OTTAWA_METADATA:
                raise ValueError(url)
            r = requests.Response()
            r.status_code = 200
            r._content = (cache/'ott.json').read_bytes()
            return r

    with patch.object(remotezip,'RemoteZip',lambda *a,**kw:zipfile.ZipFile(cache/'ott.zip')):
        return s.load_fstf(None,cache/'fstf.zip') + s.load_ottawa(Metadata())


def targets(cache, m, mode):
    rows = []
    for r in m['ahu']['manifest_'+mode.lower()]:
        info = w.parse_ahu_path(r['source_path'])
        if info['mode']!=mode or any(info[k]!=r[k] for k in ('label','specimen','rpm','filename','mechanism')):
            raise ValueError('Manifest label mismatch')
        p = cache/r['filename']
        acquire(p,'https://drive.usercontent.google.com/download?id='+r['drive_id']+'&export=download&confirm=t',r['sha256'])
        feats,_ = w.read_mat(p,r['sha256'])
        rows.append(dict(r,mode=mode,features=feats))
    return rows


def keyed(pred):
    pairs = {p.get('filename',p.get('file')):(p['truth'],p['pred']) for p in pred}
    if len(pairs)!=len(pred) or None in pairs:
        raise ValueError('Invalid prediction keys')
    return pairs


def compare(a,b):
    if keyed(a) != keyed(b):
        raise ValueError('Failed to reproduce frozen predictions')


def cross_microphone(other, test, method):
    """Only train on the other channel and never on the target specimen."""
    def vec(rows):
        return np.stack([w.feature_vector(r['features'],method) for r in rows])
    train_pool = [r for r in other if r['label'] in w.CLASSES3]
    keys = lambda rows: {(r['specimen'],r['rpm'],r['label']) for r in rows}
    if len(keys(test)) != 27 or keys(test)!=keys(train_pool):
        raise ValueError('Unmatched specimens')
    output = {}
    for _, held in w.specimen_splits(test):
        tr = [r for r in train_pool if r['specimen'] != held[0]['specimen']]
        if len(tr)!=24 or len(held)!=3 or {r['mode'] for r in tr} & {r['mode'] for r in held}:
            raise ValueError('Invalid cross-microphone split')
        model = w.classifier(vec(tr),[r['label'] for r in tr])
        output.update({r['filename']:str(v) for r,v in zip(held,model.predict(vec(held)))})
    return [output[r['filename']] for r in test]


def run(cache):
    cache.mkdir(parents=True,exist_ok=True)
    m = manifest()
    src = sources(cache)
    dst = {mode:targets(cache,m,mode) for mode in ('DM','PM')}
    result = dict(n_source=len(src),n_target=60,methods={})
    mask = np.array([r['label']!='healthy' for r in src])
    y = np.array([r['label'] for r in src])
    result['fault_source_counts'] = dict(Counter(y[mask].tolist()))
    if len(src)!=69 or mask.sum()!=48:
        raise ValueError('Unanticipated source counts')
    for method, expected in w.SOURCE_TRAIN_HASHES.items():
        vec = lambda rows:np.stack([w.feature_vector(r['features'],method) for r in rows])
        X = vec(src)
        digest = w.sha256(np.ascontiguousarray(X,dtype='<f8').tobytes())
        if digest != expected:
            raise ValueError('Source feature SHA mismatch: '+digest)
        old = w.classifier(X,y)
        new = w.classifier(X[mask],y[mask])
        item = result['methods'][method] = dict(source_sha256=digest)
        for mode,rows in dst.items():
            truth = [r['label'] for r in rows]
            old_pred = old.predict(vec(rows)).tolist()
            old_records = [dict(filename=r['filename'],truth=r['label'],pred=p) for r,p in zip(rows,old_pred)]
            compare(old_records,m['results'][f'AHU_{mode}_source_trained_external'][method]['predictions'])
            faults = [r for r in rows if r['label']!='healthy']
            lobo = w.eval_lobo(rows)[method]
            if mode=='DM':
                compare(lobo['predictions'],m['results']['AHU_DM_fault_only_leave_one_specimen_out'][method]['predictions'])
            ref = keyed(lobo.pop('predictions'))
            original = keyed(old_records)
            pred = new.predict(vec(faults)).tolist()
            crossed = cross_microphone(dst['DM' if mode=='PM' else 'PM'],faults,method)
            paired = []
            for r,p,c in zip(faults,pred,crossed):
                f = r['filename']
                paired.append(dict(filename=f, specimen=r['specimen'], rpm=r['rpm'],truth=r['label'],
                                   external4=original[f][1], external3=p, cross_mic3=c, within3=ref[f][1]))
            report = dict(external4_all=w.measure(truth,old_pred,w.CLASSES4),
                external4_fault_correct=sum(r['truth']==r['external4'] for r in paired),
                external3=w.measure([r['truth'] for r in paired],pred,w.CLASSES3),
                cross_mic3=w.measure([r['truth'] for r in paired],crossed,w.CLASSES3),
                within3=lobo, paired=paired)
            item[mode] = report
    return result


if __name__=='__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    print(json.dumps(run(p.parse_args().cache),indent=2))
