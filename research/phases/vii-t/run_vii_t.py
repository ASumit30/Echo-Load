#!/usr/bin/env python3
"""Echo-Load Phase VII-T: source-only normalization versus frozen external-lab baseline.

For research only. Neither the frozen model nor any new candidate is production-ready.
Both datasets are CC BY 4.0. Raw third-party audio is NOT redistributed.

Uses the exact frozen Phase VII-S source, pinned by SHA-256. Train on one laboratory,
then test without target-domain labels or target-domain normalization fitting.
The same datasets have informed earlier studies: all measured improvements here are
exploratory development evidence, NOT untouched final validation.
"""
from __future__ import annotations
import argparse
import hashlib
import importlib.util
import json
from collections import Counter
from pathlib import Path

import numpy as np
from scipy.fft import dct
from scipy.ndimage import gaussian_filter1d
from scipy.spatial.distance import cdist
from scipy.stats import rankdata
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.svm import SVC
from sklearn.metrics import accuracy_score, balanced_accuracy_score, confusion_matrix, f1_score

FROZEN_SHA256 = 'd4b957463bc6019218dc0cefd96a77c2de1e80eee0ab34520bd7ff337681976a'
FROZEN_PATH = Path(__file__).resolve().parent.parent / 'vii-s' / 'run_cross_lab.py'
if not FROZEN_PATH.exists():
    FROZEN_PATH = Path(__file__).resolve().parent / 'frozen_vii_s' / 'run_cross_lab.py'
if not FROZEN_PATH.exists() or hashlib.sha256(FROZEN_PATH.read_bytes()).hexdigest() != FROZEN_SHA256:
    raise RuntimeError('Frozen Phase VII-S runner missing or SHA-256 mismatch')
spec = importlib.util.spec_from_file_location('echo_vii_s_pinned', FROZEN_PATH)
base = importlib.util.module_from_spec(spec)
assert spec.loader
spec.loader.exec_module(base)

METHODS = ('frozen_hybrid', 'shape_center', 'shape_z', 'shape_robust', 'first_diff',
           'highpass3', 'highpass5', 'rank_spectrum', 'dct_skip3', 'fft_shape', 'envelope_shape')
CLASSES4 = ('healthy', 'inner', 'outer', 'ball')
CLASSES3 = ('healthy', 'inner', 'outer')


def normalize_block(vec, variant):
    x = np.asarray(vec, dtype=np.float64)
    if x.ndim != 1 or not len(x) or not np.isfinite(x).all():
        raise ValueError('Non-finite or malformed feature block')
    if variant == 'center':
        return x - np.mean(x)
    if variant == 'z':
        return (x - np.mean(x)) / (np.std(x) + 1e-6)
    if variant == 'robust':
        med = np.median(x)
        return np.clip((x-med)/(1.4826*np.median(np.abs(x-med))+1e-3), -6, 6)
    if variant == 'diff':
        return np.diff(x)
    if variant == 'hp3':
        return x-gaussian_filter1d(x, 3, mode='nearest')
    if variant == 'hp5':
        return x-gaussian_filter1d(x, 5, mode='nearest')
    if variant == 'rank':
        return (rankdata(x, method='average')-.5)/len(x)-.5
    if variant == 'dct_skip3':
        return dct(x, type=2, norm='ortho')[3:]
    raise ValueError(variant)


def get_vector(row, method):
    f = np.asarray(row['features']['fft'], dtype=float)
    e = np.asarray(row['features']['envelope'], dtype=float)
    if f.shape != (28,) or e.shape != (18,):
        raise ValueError('Expected frozen 28/18 spectral bands')
    if method == 'frozen_hybrid':
        vec = np.r_[f,e]
    elif method == 'fft_shape':
        vec = normalize_block(f, 'z')
    elif method == 'envelope_shape':
        vec = normalize_block(e, 'z')
    else:
        transforms = {'shape_center':'center','shape_z':'z','shape_robust':'robust',
                      'first_diff':'diff','highpass3':'hp3','highpass5':'hp5',
                      'rank_spectrum':'rank','dct_skip3':'dct_skip3'}
        op = transforms[method]
        vec = np.r_[normalize_block(f,op),normalize_block(e,op)]
    if not np.isfinite(vec).all():
        raise ValueError('Non-finite output')
    return vec


def prepare(records):
    for r in records:
        r['vii_t'] = {m:get_vector(r,m) for m in METHODS}


def fit_model(train, method):
    model = make_pipeline(StandardScaler(), SVC(C=2, gamma='scale', class_weight='balanced'))
    model.fit(np.stack([r['vii_t'][method] for r in train]), [r['label'] for r in train])
    return model


def measures(test, preds, classes):
    true = [r['label'] for r in test]
    pred = [str(x) for x in preds]
    return {'n':len(test),'correct':int(sum(a == b for a,b in zip(true,pred))),
            'accuracy':float(accuracy_score(true,pred)),
            'macro_f1':float(f1_score(true,pred,labels=classes,average='macro',zero_division=0)),
            'balanced_accuracy':float(balanced_accuracy_score(true,pred)),
            'healthy_false_alarms':sum(a=='healthy' and b!='healthy' for a,b in zip(true,pred)),
            'healthy_count':sum(a=='healthy' for a in true),
            'predicted_counts':dict(Counter(pred)),
            'confusion':confusion_matrix(true,pred,labels=classes).tolist(),
            'predictions':[{'record':r['name'],'truth':a,'pred':p,'sensor':r['sensor'],
                             'bearing_id':r.get('id'),'speed':r['speed']}
                           for r,a,p in zip(test,true,pred)]}


def external(train, test, classes):
    if not train or not test or len({r['source'] for r in train})!=1 or len({r['source'] for r in test})!=1:
        raise ValueError('Source and target must each contain a single laboratory')
    if train[0]['source'] == test[0]['source']:
        raise ValueError('Target must be a different laboratory')
    if set(r['label'] for r in train) != set(classes) or set(r['label'] for r in test)!=set(classes):
        raise ValueError('Unmatched class labels')
    result = {}
    for m in METHODS:
        yp = fit_model(train,m).predict(np.stack([r['vii_t'][m] for r in test]))
        result[m] = measures(test,yp,classes)
    return result


def within_source(records, group, classes):
    if len({r['source'] for r in records})!=1:
        raise ValueError('Source-only CV cannot mix laboratories')
    out = {}
    for m in METHODS:
        predictions = {}
        for held in sorted({r[group] for r in records}):
            tr = [r for r in records if r[group]!=held]
            te = [r for r in records if r[group]==held]
            if not tr or not te or {r[group] for r in tr} & {r[group] for r in te}:
                raise ValueError('Source CV group leakage')
            if set(r['label'] for r in tr)!=set(classes):
                raise ValueError('Fold missing a training fault class')
            yp=fit_model(tr,m).predict(np.stack([r['vii_t'][m] for r in te]))
            for r,p in zip(te,yp):
                predictions[r['name']]=str(p)
        if len(predictions)!=len(records):
            raise ValueError('Expected one prediction per recording')
        out[m]=measures(records,[predictions[r['name']] for r in records],classes)
    return out


def choose_from_source(cv_results):
    # Deterministic tie-breaking in predeclared method order, not by target accuracy.
    return max(METHODS,key=lambda m:(cv_results[m]['macro_f1'],-METHODS.index(m)))


def ood_gate(source, target, method, group):
    if {r['source'] for r in source} == {r['source'] for r in target}:
        raise ValueError('OOD needs different laboratories')
    scaler = StandardScaler().fit(np.stack([r['vii_t'][method] for r in source]))
    z = scaler.transform(np.stack([r['vii_t'][method] for r in source]))
    calibration=[]
    for index,r in enumerate(source):
        allowed=np.array([other[group]!=r[group] for other in source],dtype=bool)
        if not allowed.any():
            raise ValueError('No group-independent calibration reference')
        calibration.append(float(cdist(z[index:index+1],z[allowed]).min()))
    cutoff=float(np.quantile(calibration,.95))
    y=scaler.transform(np.stack([r['vii_t'][method] for r in target]))
    distances=cdist(y,z).min(axis=1)
    reject=distances>cutoff
    return {'threshold':cutoff,'calibration_records':len(calibration),
            'source_calibration_reject':int(sum(s>cutoff for s in calibration)),
            'test_total':len(target),'test_reject':int(np.sum(reject)),
            'test_accept':int(np.sum(~reject)),
            'test_min':float(np.min(distances)),'test_median':float(np.median(distances)),
            'accept_mask':[bool(x) for x in ~reject]}


def experiment(fstf,ottawa):
    prepare(fstf+ottawa)
    f3=[r for r in fstf if r['label']!='ball']
    o3=[r for r in ottawa if r['label']!='ball']
    scenarios={
        'FSTF_to_Ottawa_four':(fstf,ottawa,CLASSES4),
        'Ottawa_to_FSTF_four':(ottawa,fstf,CLASSES4),
        'FSTF_to_Ottawa_three_loadcontrol':(f3,o3,CLASSES3),
        'Ottawa_to_FSTF_three_loadcontrol':(o3,f3,CLASSES3),
        'Ottawa_to_FSTF_1800_four':(ottawa,[r for r in fstf if r['speed']==1800],CLASSES4)
    }
    external_data={k:external(*v) for k,v in scenarios.items()}
    internal_data={
        'FSTF_four':within_source(fstf,'speed',CLASSES4),
        'Ottawa_four':within_source(ottawa,'id',CLASSES4),
        'FSTF_three':within_source(f3,'speed',CLASSES3),
        'Ottawa_three':within_source(o3,'id',CLASSES3)}
    selected={}
    for k,cv_key,ex_key in [
        ('FSTF_to_Ottawa_four','FSTF_four','FSTF_to_Ottawa_four'),
        ('Ottawa_to_FSTF_four','Ottawa_four','Ottawa_to_FSTF_four'),
        ('FSTF_to_Ottawa_three','FSTF_three','FSTF_to_Ottawa_three_loadcontrol'),
        ('Ottawa_to_FSTF_three','Ottawa_three','Ottawa_to_FSTF_three_loadcontrol')]:
        model=choose_from_source(internal_data[cv_key])
        selected[k]={'source_selected':model,
                     'source_internal_f1':internal_data[cv_key][model]['macro_f1'],
                     'external_correct':external_data[ex_key][model]['correct'],
                     'external_n':external_data[ex_key][model]['n'],
                     'external_f1':external_data[ex_key][model]['macro_f1']}
    ood={}
    for name,src,tgt,grp,external_key in [
        ('FSTF_to_Ottawa',fstf,ottawa,'speed','FSTF_to_Ottawa_four'),
        ('Ottawa_to_FSTF',ottawa,fstf,'id','Ottawa_to_FSTF_four')]:
        ood[name]={}
        for method in ('frozen_hybrid','envelope_shape','highpass3'):
            gate=ood_gate(src,tgt,method,grp)
            flags=gate.pop('accept_mask')
            preds=external_data[external_key][method]['predictions']
            accepted=[p for p,accepted in zip(preds,flags) if accepted]
            gate.update({'accepted_correct':sum(p['truth']==p['pred'] for p in accepted),
                         'accepted_healthy_fp':sum(p['truth']=='healthy' and p['pred']!='healthy' for p in accepted),
                         'accepted_healthy_total':sum(p['truth']=='healthy' for p in accepted)})
            ood[name][method]=gate
    assert external_data['FSTF_to_Ottawa_four']['frozen_hybrid']['correct']==10
    assert external_data['Ottawa_to_FSTF_four']['frozen_hybrid']['correct']==5
    assert external_data['FSTF_to_Ottawa_three_loadcontrol']['frozen_hybrid']['correct']==10
    assert external_data['Ottawa_to_FSTF_three_loadcontrol']['frozen_hybrid']['correct']==4
    inventory={r['source']+'|'+r['name']:{'sha256':r['sha256'],'label':r['label'],
               'sensor':r['sensor'],'speed':r['speed'],'bearing_id':r.get('id')}
               for r in fstf+ottawa}
    return {'protocols':external_data,'internal_source_cv':internal_data,
            'source_only_model_selection':selected,'ood':ood,
            'source_inventory':inventory,
            'provenance':{'FSTF':'10.17632/n9y9c7xrz3.1',
                          'Ottawa':'10.17632/y2px5tg92h.5',
                          'n_fstf':len(fstf),'n_ottawa':len(ottawa),
                          'frozen_runner_sha256':FROZEN_SHA256,
                          'license':'CC BY 4.0 for both datasets'},
            'limitations':['Both external datasets were used previously for research development; not an untouched holdout',
              'Source-only model choice uses group-disjoint CV; target labels used for evaluation only',
              'All data are 2-second excerpts normalized to 16 kHz; modalities and rigs differ',
              'Ottawa ball fault recordings have different load metadata; three-class control excludes ball class',
              'Cross-laboratory target records may share source equipment; only laboratories are independent',
              'OOD threshold from source-only 95th-percentile leave-group-out distances; not a calibrated guarantee']}



def is_transient_upstream_error(err):
    # remotezip wraps the provider's HTTP 502/503 in RemoteIOError, which is
    # NOT requests.exceptions.HTTPError. Retry only these two gateway codes.
    import requests
    from remotezip import RemoteIOError
    if not isinstance(err, (requests.exceptions.HTTPError, RemoteIOError)):
        return False
    msg = str(err)
    return any(f'{code} ' in msg or f'{code}:' in msg for code in (502,503))


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--fstf-zip',type=Path,default=None)
    p.add_argument('--out',type=Path,default=Path('results_vii_t.json'))
    args=p.parse_args()
    sess=base.request_session()
    fstf=base.load_fstf(sess,args.fstf_zip)
    try:
        ottawa=base.load_ottawa(sess)
    except Exception as err:
        # A transient official Mendeley redirect/Range 502 may be recoverable via
        # the SAME official ZIP's short-lived signed S3 URL, no mirror substitutions.
        if not is_transient_upstream_error(err):
            raise
        stream=sess.get(base.OTTAWA_URL,stream=True,timeout=45)
        stream.raise_for_status()
        signed_url=stream.url
        stream.close()
        original=base.OTTAWA_URL
        base.OTTAWA_URL=signed_url
        try:
            ottawa=base.load_ottawa(sess)
        finally:
            base.OTTAWA_URL=original
    result=experiment(fstf,ottawa)
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.write_text(json.dumps(result,indent=2,sort_keys=True)+'\n',encoding='utf-8')
    for proto in ('FSTF_to_Ottawa_four','Ottawa_to_FSTF_four'):
        a=result['protocols'][proto]
        print(proto,'frozen',a['frozen_hybrid']['correct'],'/',a['frozen_hybrid']['n'],
              'envelope_shape',a['envelope_shape']['correct'],'/',a['envelope_shape']['n'])
    print('Research-only results:',args.out)

if __name__ == '__main__':
    main()