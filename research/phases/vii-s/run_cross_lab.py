#!/usr/bin/env python3
"""Echo-Load Phase VII-S: cross-laboratory microphone-only bearing diagnosis.

Sources (original recording bytes are downloaded, verified and not redistributed):
 FSTF: 10.17632/n9y9c7xrz3.1 (CC BY 4.0)
 Ottawa: 10.17632/y2px5tg92h.5 (CC BY 4.0)

This is an exploratory external-domain benchmark. NO target labels are used for
training or model fitting, but results informed by this dataset are development
results, not unbiased final evidence. All versions, choices and expected record
counts are pinned. Do not deploy derived models to production.
"""
from __future__ import annotations
import argparse
import hashlib
import io
import json
import re
import zipfile
from pathlib import Path

import numpy as np
import requests
import scipy.io as sio
from scipy.fft import dct
from scipy import signal as ss
from scipy.spatial.distance import cdist
from sklearn.dummy import DummyClassifier
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

FSTF_URL = 'https://data.mendeley.com/public-api/zip/n9y9c7xrz3/download/1'
FSTF_SHA256 = '6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d'
OTTAWA_METADATA = 'https://data.mendeley.com/public-api/datasets/y2px5tg92h'
OTTAWA_URL = 'https://data.mendeley.com/public-api/zip/y2px5tg92h/download/5'
OTTAWA_DOI = '10.17632/y2px5tg92h.5'
SAMPLE_RATE = 16000
FRAME_N = 32000  # Exactly 2 seconds, one window per source recording.
FFT_EDGES = np.geomspace(20, 7500, 29)
ENV_EDGES = np.geomspace(4, 600, 19)
CLASSES = ('healthy', 'inner', 'outer', 'ball')
METHODS = ('majority', 'rms', 'fft', 'envelope', 'cepstral', 'hybrid')
FILTER = ss.butter(4, [700, 6500], btype='bandpass', fs=SAMPLE_RATE, output='sos')


def sha256_bytes(raw: bytes) -> str:
    return hashlib.sha256(raw).hexdigest()


def request_session() -> requests.Session:
    sess = requests.Session()
    sess.headers.update({'User-Agent': 'Mozilla/5.0', 'Referer': 'https://data.mendeley.com/'})
    return sess


def logbands(freq, power, edges):
    return np.asarray([
        np.log10(np.mean(power[(freq >= low) & (freq < high)]) + 1e-20)
        if np.any((freq >= low) & (freq < high)) else -20.
        for low, high in zip(edges[:-1], edges[1:])
    ], dtype=np.float64)


def feature_extract(raw_audio: np.ndarray, original_rate: int):
    signal = np.asarray(raw_audio, dtype=np.float64)[:2 * original_rate]
    if len(signal) != 2 * original_rate or not np.isfinite(signal).all():
        raise ValueError('Recording lacks exactly two valid seconds')
    if original_rate == 44100:
        x = ss.resample_poly(signal, 160, 441)
    elif original_rate == 42000:
        x = ss.resample_poly(signal, 8, 21)
    else:
        raise ValueError('Unsupported acquisition frequency')
    assert len(x) == FRAME_N
    x = x - np.mean(x)
    rms = np.sqrt(np.mean(x * x) + 1e-20)
    x = x / max(rms, 1e-10)
    ff, ps = ss.welch(x, fs=SAMPLE_RATE, nperseg=4096, noverlap=2048)
    fft = logbands(ff, ps, FFT_EDGES)
    filtered = ss.sosfiltfilt(FILTER, x)
    envelope = np.abs(ss.hilbert(filtered))
    envelope -= np.mean(envelope)
    fe, pe = ss.welch(envelope, fs=SAMPLE_RATE, nperseg=16384, noverlap=8192)
    env = logbands(fe, pe, ENV_EDGES)
    result = {
        'rms': np.asarray([np.log10(rms + 1e-20)]),
        'fft': fft,
        'envelope': env,
        'hybrid': np.r_[fft, env],
        'cepstral': dct(fft, type=2, norm='ortho')[1:14],
    }
    if not all(np.isfinite(v).all() for v in result.values()):
        raise ValueError('Non-finite features')
    return result


def load_fstf(sess: requests.Session, cached_zip: Path | None):
    if cached_zip is not None and cached_zip.exists():
        buf = cached_zip.read_bytes()
    else:
        reply = sess.get(FSTF_URL, timeout=150)
        reply.raise_for_status()
        buf = reply.content
        if cached_zip is not None:
            cached_zip.parent.mkdir(parents=True, exist_ok=True)
            cached_zip.write_bytes(buf)
    if sha256_bytes(buf) != FSTF_SHA256:
        raise ValueError('FSTF source ZIP SHA-256 mismatch')
    rows = []
    with zipfile.ZipFile(io.BytesIO(buf)) as z:
        if z.testzip() is not None:
            raise ValueError('Damaged FSTF archive entry')
        for entry in z.infolist():
            name = entry.filename
            if not name.endswith('.mat') or 'Case ' not in name:
                continue
            matched = re.search(r'Case ([1-6])', name)
            if not matched:
                raise ValueError('Unrecognized FSTF folder label')
            label = ('inner', 'outer', 'ball', 'healthy', 'looseness', 'combined')[int(matched.group(1))-1]
            if label not in CLASSES:
                continue
            sensor = ('stethoscope' if 'Datasets 1-' in name else
                      'direct' if 'Datasets 2-' in name else None)
            if sensor is None:
                raise ValueError('Unknown FSTF acquisition mode')
            if 'First speed' in name:
                speed = 600
            elif 'Second speed' in name:
                speed = 1200
            elif 'Third speed' in name:
                speed = 1800
            else:
                rpm = re.findall(r'([0-9]{3,4})rpm', name.replace(' ', ''))
                if not rpm:
                    raise ValueError('Missing FSTF speed group')
                speed = min((600, 1200, 1800), key=lambda v: abs(v-int(rpm[-1])))
            raw = z.read(entry)
            mat = sio.loadmat(io.BytesIO(raw), squeeze_me=True)['x']
            rows.append({'source': 'FSTF', 'name': name.rsplit('/', 1)[-1],
                         'label': label, 'speed': speed, 'sensor': sensor,
                         'sha256': sha256_bytes(raw),
                         'features': feature_extract(mat, 44100)})
    if len(rows) != 24:
        raise ValueError(f'Expected 24 FSTF recordings; found {len(rows)}')
    return rows


def load_ottawa(sess: requests.Session):
    import remotezip  # dependency required only for source archive access
    meta_resp = sess.get(OTTAWA_METADATA, timeout=60)
    meta_resp.raise_for_status()
    metadata = meta_resp.json()
    if metadata['version'] != 5 or metadata['doi']['id'] != OTTAWA_DOI:
        raise ValueError('Ottawa version/DOI mismatch')
    verified = {f['filename']: f['content_details']['sha256_hash']
                for f in metadata['files'] if f['filename'].endswith('.mat')}
    if len(verified) != 60:
        raise ValueError('Expected 60 Ottawa MATLAB file hashes')
    rows = []
    with remotezip.RemoteZip(OTTAWA_URL, session=sess) as z:
        entries = [entry for entry in z.infolist() if entry.filename.endswith('.mat')]
        if len(entries) != 60:
            raise ValueError('Expected 60 Ottawa MATLAB archive members')
        for entry in entries:
            name = entry.filename.rsplit('/', 1)[-1]
            m = re.fullmatch(r'([HIBOC])_(\d+)_(\d)\.mat', name)
            if m is None:
                raise ValueError(f'Unexpected Ottawa name: {name}')
            fault, specimen, stage = m.groups()
            specimen, stage = int(specimen), int(stage)
            if specimen > 15:
                continue  # Cage defects have no corresponding FSTF fault label.
            expected_family = ('I' if specimen <= 5 else 'O' if specimen <= 10 else 'B')
            if (stage == 0 and fault != 'H') or (stage > 0 and fault != expected_family):
                raise ValueError('Inconsistent specimen/fault identity')
            buf = z.read(entry.filename)
            sha = sha256_bytes(buf)
            if sha != verified[name]:
                raise ValueError(f'Original Ottawa source SHA-256 mismatch: {name}')
            original = sio.loadmat(io.BytesIO(buf), squeeze_me=True)[name[:-4]]
            if original.shape != (420000, 5):
                raise ValueError('Unexpected microphone-channel layout')
            label = {'H':'healthy','I':'inner','O':'outer','B':'ball'}[fault]
            rows.append({'source': 'Ottawa', 'name': name, 'label': label,
                         'speed':1800,'sensor':'microphone', 'id':specimen,
                         'stage':stage,'load':float(original[0,3]),'sha256':sha,
                         'features': feature_extract(original[:,1], 42000)})
    if len(rows) != 45 or len({r['id'] for r in rows}) != 15:
        raise ValueError('Unexpected Ottawa specimen/record count')
    return rows


def evaluate_external(source, target):
    if len({r['source'] for r in source}) != 1 or len({r['source'] for r in target}) != 1:
        raise ValueError('Mixed-source training or testing is forbidden')
    if source[0]['source'] == target[0]['source']:
        raise ValueError('External evaluation requires distinct laboratories')
    classes = sorted(set(r['label'] for r in source)|set(r['label'] for r in target))
    y_source = [r['label'] for r in source]
    y_true = [r['label'] for r in target]
    results = {}
    for method in METHODS:
        if method == 'majority':
            model = DummyClassifier(strategy='most_frequent')
            model.fit(np.ones((len(source),1)), y_source)
            y_pred = model.predict(np.ones((len(target),1)))
        else:
            model = make_pipeline(StandardScaler(), SVC(C=2, gamma='scale', class_weight='balanced'))
            model.fit(np.stack([r['features'][method] for r in source]), y_source)
            y_pred = model.predict(np.stack([r['features'][method] for r in target]))
        results[method] = {
            'n_train':len(source),'n_test':len(target),
            'correct':int(np.sum(np.asarray(y_true)==y_pred)),
            'accuracy':float(accuracy_score(y_true, y_pred)),
            'macro_f1':float(f1_score(y_true,y_pred,labels=classes,average='macro',zero_division=0)),
            'balanced_accuracy':float(balanced_accuracy_score(y_true,y_pred)),
            'healthy_fpr':float(sum(a=='healthy' and p!='healthy' for a,p in zip(y_true,y_pred)) /
                max(1,sum(a=='healthy' for a in y_true))),
            'fault_missed':int(sum(a!='healthy' and p=='healthy' for a,p in zip(y_true,y_pred))),
            'classes':classes,'confusion':confusion_matrix(y_true,y_pred,labels=classes).tolist(),
            'predictions':[{'record':row['name'],'truth':truth,'pred':str(guess),
                            'source':row['source'],'sensor':row['sensor'],
                            'speed':row['speed'],'id':row.get('id'),'stage':row.get('stage')}
                           for row,truth,guess in zip(target,y_true,y_pred)]
        }
    return results


def ood_check(source, target, method, group):
    scaler = StandardScaler().fit(np.stack([row['features'][method] for row in source]))
    x = scaler.transform(np.stack([row['features'][method] for row in source]))
    d_cal = []
    for index,row in enumerate(source):
        if group == 'ottawa':
            mask=np.asarray([other['id']!=row['id'] for other in source])
        elif group == 'fstf_speed':
            mask=np.asarray([other['speed']!=row['speed'] for other in source])
        else:
            raise ValueError(group)
        d_cal.append(float(cdist(x[index:index+1],x[mask]).min()))
    threshold = float(np.quantile(d_cal, .95))
    y = scaler.transform(np.stack([row['features'][method] for row in target]))
    distances = cdist(y,x).min(axis=1)
    return {'n':len(target),'reject_n':int(np.sum(distances>threshold)),
            'reject_rate':float(np.mean(distances>threshold)),
            'cutoff':threshold,'calibration_n':len(d_cal),
            'test_min':float(np.min(distances)), 'test_median':float(np.median(distances)),
            'test_max':float(np.max(distances))}


def experiment(fstf, ottawa):
    subset_fstf = [r for r in fstf if r['label']!='ball']
    subset_ottawa = [r for r in ottawa if r['label']!='ball']
    protocols = {
      'FSTF_both_to_Ottawa_four': (fstf, ottawa),
      'Ottawa_to_FSTF_both_four': (ottawa, fstf),
      'Ottawa_to_FSTF_1800_four': (ottawa,[r for r in fstf if r['speed']==1800]),
      'FSTF_direct_to_Ottawa_four': ([r for r in fstf if r['sensor']=='direct'],ottawa),
      'FSTF_stethoscope_to_Ottawa_four': ([r for r in fstf if r['sensor']=='stethoscope'],ottawa),
      'Ottawa_to_FSTF_direct_four': (ottawa,[r for r in fstf if r['sensor']=='direct']),
      'Ottawa_to_FSTF_stethoscope_four': (ottawa,[r for r in fstf if r['sensor']=='stethoscope']),
      'FSTF_both_to_Ottawa_three_loadcontrol': (subset_fstf,subset_ottawa),
      'Ottawa_to_FSTF_both_three_loadcontrol': (subset_ottawa,subset_fstf),
      'Ottawa_to_FSTF_1800_three_loadcontrol': (subset_ottawa,[r for r in subset_fstf if r['speed']==1800]),
    }
    evaluated = {name:evaluate_external(source,target) for name,(source,target) in protocols.items()}
    ood = {}
    for name,source,target,split in (
        ('FSTF_to_Ottawa',fstf,ottawa,'fstf_speed'),
        ('Ottawa_to_FSTF',ottawa,fstf,'ottawa')):
        ood[name] = {f:ood_check(source,target,f,split) for f in ('fft','envelope','hybrid')}
    inventory = {r['source']+'|'+r['name']:{'sha256':r['sha256'],'label':r['label'],
                 'speed':r['speed'],'sensor':r['sensor'], 'bearing_id':r.get('id')}
                 for r in fstf+ottawa}
    return {'protocols':evaluated,'ood':ood,'source_inventory':inventory,
            'provenance':{'FSTF':{'doi':'10.17632/n9y9c7xrz3.1','sha256_archive':FSTF_SHA256,'n_source':24},
                          'Ottawa':{'doi':OTTAWA_DOI,'version':5,'n_source':45},
                          'license':'Both CC BY 4.0'},
            'caveats':['No original audio redistribution',
                       'Ottawa ball recordings collected under load 0, others under load 400',
                       'FSTF and Ottawa differ in recording setup; source-only transfer is not calibrated',
                       'FSTF same physical rig across speeds; Ottawa 15 physical bearing specimens in shared classes',
                       'Four-class comparisons are not directly comparable with earlier five-class Ottawa-only LOBO']}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fstf-zip',type=Path,default=None,help='Optional locally cached original 75MB FSTF zip')
    parser.add_argument('--out',type=Path,default=Path('results_cross_lab.json'))
    args=parser.parse_args()
    sess=request_session()
    fstf=load_fstf(sess,args.fstf_zip)
    ottawa=load_ottawa(sess)
    result=experiment(fstf,ottawa)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2)+'\n',encoding='utf-8')
    for protocol in ('FSTF_both_to_Ottawa_four','Ottawa_to_FSTF_both_four'):
        print(protocol, 'hybrid', result['protocols'][protocol]['hybrid']['correct'], '/', result['protocols'][protocol]['hybrid']['n_test'])
    print('Results:',args.out)

if __name__=='__main__':main()