"""Exploratory AHU-independent position test. Use only microphone column 8."""
import argparse
from hashlib import sha256
from io import BytesIO
from itertools import product
import json
from pathlib import Path
import sys

import numpy as np
from sklearn.metrics import confusion_matrix
from position_data import ELEMENTS, POSITIONS, BINS

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent/'vii-u'))
if sha256((HERE.parent/'vii-u/run_vii_u.py').read_bytes()).hexdigest() != '31d55a89981990a8254d6fbebc029cf0ea0d5ef63effb5fac5468cfd9a50a2d7':
    raise ValueError('VII-U changed')
import run_vii_u as u


def folds(rows):
    keys = {(r['element'], r['position'], r['bin']) for r in rows}
    if (keys != set(product(ELEMENTS, POSITIONS, BINS)) or len(rows) != len(keys)
            or len({r['sha256'] for r in rows}) != len(rows)):
        raise ValueError('Incomplete grid or repeated recordings')
    for elem, rpm in product(ELEMENTS,BINS):
        train = [i for i,r in enumerate(rows) if r['element'] != elem and r['bin'] != rpm]
        test = [i for i,r in enumerate(rows) if r['element'] == elem and r['bin'] == rpm]
        yield train, test


def run(cache):
    rows = json.loads((HERE/'position_manifest.json').read_text())
    splits = list(folds(rows))
    xs = []
    for r in rows:
        raw = (cache/r['name']).read_bytes()
        if sha256(raw).hexdigest() != r['sha256']:
            raise ValueError(r['name'])
        data = np.loadtxt(BytesIO(raw),delimiter=',')
        if data.shape != (250000,8) or not np.isfinite(data[:,7]).all():
            raise ValueError('Bad CSV')
        xs.append(u.features_50khz(data[:100000,7]))
    y = np.array([r['position'] for r in rows])
    out = {}
    for method in (*u.MODES, 'rpm_only'):
        X = (np.array([[r['rpm']] for r in rows]) if method == 'rpm_only'
             else np.stack([u.vector(f,method) for f in xs]))
        pred = np.full(y.shape, '', dtype=y.dtype)
        for tr, te in splits:
            clf = u.make_pipeline(u.StandardScaler(), u.SVC(C=2,gamma='scale',class_weight='balanced'))
            pred[te] = clf.fit(X[tr],y[tr]).predict(X[te])
        if (pred == '').any():
            raise ValueError('Missing predictions')
        hits = pred == y
        pairs = [int(hits[te].sum()) for _,te in splits]
        out[method] = dict(n=len(rows), correct=int(hits.sum()), order=list(POSITIONS),
            confusion=confusion_matrix(y,pred,labels=POSITIONS).tolist(),
            correct_by_element={e:int(hits[[r['element']==e for r in rows]].sum()) for e in ELEMENTS},
            pairs_with_0_1_2_correct=[pairs.count(i) for i in range(3)],
            predictions={r['name']:str(p) for r,p in zip(rows,pred)})
    return out


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('cache',type=Path)
    print(json.dumps(run(p.parse_args().cache),indent=2))
