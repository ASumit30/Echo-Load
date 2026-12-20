#!/usr/bin/env python3
"""Echo-Load VII-U: preregistered MAFAULDA microphone-only third-source evaluation.

Independent research, NOT production. No target-sample training, fitting, or tuning.
Use official MAFAULDA original CSV microphone column 8 only, without redistributing data.
See PREREGISTRATION.md and TARGET_SELECTION.md in the repository for frozen decisions.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import io
import json
from pathlib import Path

import numpy as np
import scipy.signal as signal
from sklearn.metrics import (accuracy_score, balanced_accuracy_score,
                             confusion_matrix, f1_score, classification_report)
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC

FROZEN_SHA256 = 'd4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a'
FROZEN_PATH = Path(__file__).resolve().parent.parent / 'vii-s' / 'run_cross_lab.py'
if not FROZEN_PATH.exists():
    FROZEN_PATH = Path(__file__).resolve().parent / 'frozen_vii_s' / 'run_cross_lab.py'
if not FROZEN_PATH.exists() or hashlib.sha256(FROZEN_PATH.read_bytes()).hexdigest() != FROZEN_SHA256:
    raise RuntimeError('Frozen Phase VII-S acoustic source missing / hash differs')
spec = importlib.util.spec_from_file_location('echo_vii_u_frozen', FROZEN_PATH)
base = importlib.util.module_from_spec(spec)
assert spec.loader is not None
spec.loader.exec_module(base)

ROOT = 'https://www02.smt.ufrj.br/~offshore/mfs/database/mafaulda/'
BINS_RPM = (900, 1200, 1500, 1800, 2100, 2400, 2700, 3000)
CLASSES = ('healthy', 'inner', 'outer', 'ball')
GROUPS = {
    'healthy': ('normal/', 'normal', 'healthy'),
    # Original archive says cage_fault; provisional interpretation only.
    'inner_provisional': ('underhang/cage_fault/0g/', 'underhang', 'inner'),
    'outer': ('underhang/outer_race/0g/', 'underhang', 'outer'),
    'ball': ('underhang/ball_fault/0g/', 'underhang', 'ball'),
}
MODES = ('frozen_hybrid', 'envelope_shape')


def features_50khz(microphone):
    """Identical VII-S features, with the preregistered 50 kHz -> 16 kHz converter."""
    waveform = np.asarray(microphone, dtype=np.float64)
    if waveform.shape != (100000,) or not np.isfinite(waveform).all():
        raise ValueError('Exactly 100,000 finite microphone samples required')
    x = signal.resample_poly(waveform, 8, 25)
    if x.shape != (base.FRAME_N,):
        raise ValueError('Resampled recording must have 32,000 samples')
    x = x - np.mean(x)
    rms = np.sqrt(np.mean(x*x) + 1e-20)
    x = x/max(rms, 1e-10)
    freq, pwr = signal.welch(x, fs=base.SAMPLE_RATE, nperseg=4096, noverlap=2048)
    fft = base.logbands(freq, pwr, base.FFT_EDGES)
    bp = signal.sosfiltfilt(base.FILTER, x)
    envelope = np.abs(signal.hilbert(bp))
    envelope -= np.mean(envelope)
    efreq, epwr = signal.welch(envelope, fs=base.SAMPLE_RATE,
                              nperseg=16384, noverlap=8192)
    env = base.logbands(efreq, epwr, base.ENV_EDGES)
    result = {'fft': fft, 'envelope': env, 'hybrid': np.r_[fft, env]}
    if fft.size != 28 or env.size != 18 or not all(np.isfinite(v).all() for v in result.values()):
        raise ValueError('Unexpected acoustic feature shape or nonfinite values')
    return result


def vector(features, mode):
    e = np.asarray(features['envelope'], dtype=np.float64)
    if mode == 'frozen_hybrid':
        return np.asarray(features['hybrid'], dtype=np.float64)
    if mode == 'envelope_shape':
        return (e - e.mean()) / (e.std() + 1e-6)
    raise ValueError('Unregistered feature choice')


def choose_by_frozen_bins(members_by_archive):
    """Deterministic metadata-only selection, no target-audio access."""
    selected = []
    for raw_group, (prefix, archive, label) in GROUPS.items():
        candidates = []
        for member in members_by_archive[archive]:
            path = member.filename
            if not(path.startswith(prefix) and path.endswith('.csv')):
                continue
            nominal_hz = float(path.rsplit('/', 1)[-1][:-4])
            candidates.append((nominal_hz * 60, path, member.file_size))
        used = set()
        for bin_rpm in BINS_RPM:
            matched = sorted((a for a in candidates if a[1] not in used and
                             abs(a[0]-bin_rpm) <= 150),
                             key=lambda a: (abs(a[0]-bin_rpm), a[1]))
            if not matched:
                raise ValueError(f'Preregistered speed bin unavailable: {raw_group} {bin_rpm}')
            rpm, path, size = matched[0]
            used.add(path)
            selected.append({'raw_group':raw_group, 'archive':archive, 'path':path,
                             'mapped_class':label, 'target_rpm':bin_rpm,
                             'nominal_rpm':float(rpm), 'original_bytes':size})
    if len(selected)!=32 or len({r['path'] for r in selected})!=32:
        raise ValueError('Frozen selection requires exactly 32 unique raw recordings')
    return selected


def read_third_source():
    import remotezip
    import requests
    session = requests.Session()
    session.headers.update({'User-Agent':'Mozilla/5.0'})
    with remotezip.RemoteZip(ROOT+'normal.zip', session=session) as norm, \
         remotezip.RemoteZip(ROOT+'underhang.zip', session=session) as bearing:
        archives={'normal':norm, 'underhang':bearing}
        selected=choose_by_frozen_bins({k:arc.infolist() for k,arc in archives.items()})
        rows=[]
        for entry in selected:
            raw=archives[entry['archive']].read(entry['path'])
            # Primary-data documentation: 250,000 rows x 8 columns; microphone is last.
            if raw.count(b'\n') != 250000:
                raise ValueError('Unexpected CSV length: '+entry['path'])
            x=np.loadtxt(io.BytesIO(raw), delimiter=',', usecols=(7,),
                         max_rows=100000, dtype=np.float64)
            row=dict(entry)
            row['sha256']=hashlib.sha256(raw).hexdigest()
            row['features']=features_50khz(x)
            rows.append(row)
            print('Verified target %d/%d' % (len(rows),len(selected)),flush=True)
        return rows


def train_models(source):
    if len(source)!=69 or {r['source'] for r in source}!={'FSTF','Ottawa'}:
        raise ValueError('Training sources must be the frozen 24+45 recordings')
    label=np.asarray([r['label'] for r in source])
    if set(label)!=set(CLASSES):
        raise ValueError('Unexpected source classes')
    models={}
    hashes={}
    for method in MODES:
        train=np.stack([vector(r['features'],method) for r in source])
        model=make_pipeline(StandardScaler(),SVC(C=2,gamma='scale',class_weight='balanced'))
        model.fit(train,label)
        models[method]=model
        hashes[method]=hashlib.sha256(np.ascontiguousarray(train,dtype='<f8').tobytes()).hexdigest()
    return models,hashes


def evaluate_fixed(models, target):
    if len(target)!=32 or {r['mapped_class'] for r in target}!=set(CLASSES):
        raise ValueError('Target selection invalid')
    true=np.asarray([r['mapped_class'] for r in target],dtype=str)
    result={}
    for mode in MODES:
        preds=[str(p) for p in models[mode].predict(np.stack([vector(r['features'],mode) for r in target]))]
        cls=list(CLASSES)
        cr=classification_report(true,preds,labels=cls,output_dict=True,zero_division=0)
        healthy_n=sum(a=='healthy' for a in true)
        subset=[(a,p) for a,p in zip(true,preds) if a!='inner']
        y3=[a for a,p in subset];p3=[p for a,p in subset]
        scores3=classification_report(y3,p3,labels=['healthy','outer','ball'],
                                      output_dict=True,zero_division=0)
        result[mode]={
            'n':len(true),'correct':sum(a==p for a,p in zip(true,preds)),
            'accuracy':float(accuracy_score(true,preds)),
            'macro_f1':float(f1_score(true,preds,labels=cls,average='macro',zero_division=0)),
            'balanced_accuracy':float(balanced_accuracy_score(true,preds)),
            'healthy_false_alarms':sum(a=='healthy' and p!='healthy' for a,p in zip(true,preds)),
            'healthy_total':healthy_n,
            'classes':cls,'confusion':confusion_matrix(true,preds,labels=cls).tolist(),
            'per_class_recall':{k:float(cr[k]['recall']) for k in cls},
            'unambiguous3':{'n':len(subset), 'correct':sum(a==p for a,p in subset),
                'accuracy':float(accuracy_score(y3,p3)),
                'macro_f1_in_3_defined_classes':float(scores3['macro avg']['f1-score']),
                'predicted_as_provisional_inner':sum(p=='inner' for p in p3)},
            'predictions':[{'path':r['path'],'raw_folder_label':r['raw_group'],
                           'mapped_label':r['mapped_class'],'target_bin_rpm':r['target_rpm'],
                           'nominal_rpm':r['nominal_rpm'],'raw_sha256':r['sha256'],
                           'predicted':p} for r,p in zip(target,preds)]}
    return result


def load_ottawa_with_signed_url(sess):
    # Official Mendeley gateway sometimes fails mid-range with HTTP 502.
    # Following the SAME official endpoint's signed redirect never uses a mirror.
    response=sess.get(base.OTTAWA_URL,stream=True,timeout=60)
    response.raise_for_status()
    signed=response.url
    response.close()
    original=base.OTTAWA_URL
    base.OTTAWA_URL=signed
    try:
        return base.load_ottawa(sess)  # SHA-256 verification remains mandatory.
    finally:
        base.OTTAWA_URL=original


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--fstf-zip',type=Path,default=None,
                        help='Optional original SHA-verified FSTF source archive')
    parser.add_argument('--out',type=Path,default=Path('results_vii_u.json'))
    args=parser.parse_args()
    sess=base.request_session()
    fstf=base.load_fstf(sess,args.fstf_zip)
    ottawa=load_ottawa_with_signed_url(sess)
    models,source_hashes=train_models(fstf+ottawa)
    # Important: source-only models trained before third-source audio is accessed.
    target=read_third_source()
    result=evaluate_fixed(models,target)
    output={
       'preregistration':'research/phases/vii-u/PREREGISTRATION.md',
       'target_selection':'research/phases/vii-u/TARGET_SELECTION.md',
       'source_datasets':{'FSTF':'10.17632/n9y9c7xrz3.1',
                          'Ottawa':'10.17632/y2px5tg92h.5'},
       'third_source':'MAFAULDA, UFRJ, official normal.zip and underhang.zip',
       'raw_license':'Explicit MAFAULDA redistribution license not established; raw files not bundled',
       'provisional_label_warning':'cage_fault directory mapped to inner race provisionally; source documents conflict',
       'physical_specimen_warning':'Eight speeds per class may reuse one defective bearing; no unseen-specimen claim',
       'source_train_features_sha256':source_hashes,
       'third_source_sample_count':len(target),
       'models':result,
    }
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(output,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    for method in MODES:
        a=result[method]
        print('%s %d/%d macroF1 %.4f healthyFP %d/%d' %
              (method,a['correct'],a['n'],a['macro_f1'],
               a['healthy_false_alarms'],a['healthy_total']))
    print('Saved',args.out)

if __name__=='__main__':
    main()
