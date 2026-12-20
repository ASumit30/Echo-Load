#!/usr/bin/env python3
"""Echo-Load Phase VII-R: specimen-disjoint real acoustic diagnosis robustness.

Reproduces experiments performed on UORED-VAFCLS v5, DOI 10.17632/y2px5tg92h.5.
Original dataset: Mert Sehri & Patrick Dumond, CC BY 4.0.
No images, vibration signals, live production code, or test-bearing labels are
used as model features. This script imports the unmodified Phase VII-Q source.

This is an exploratory benchmark, not a production predictive maintenance model.
"""
from __future__ import annotations
import argparse
import hashlib
import json
import sys
from pathlib import Path
from collections import Counter

import numpy as np
from scipy.spatial.distance import cdist
from sklearn.preprocessing import StandardScaler
from sklearn.pipeline import make_pipeline
from sklearn.svm import SVC
from sklearn.metrics import confusion_matrix, f1_score, accuracy_score

FROZEN_Q_SHA256 = 'f5b874e25168c428ca3baddc0d10e7c7f9ca1f30bb48baae48719905e155547e'
Q_SOURCE = Path(__file__).parent/'frozen_vii_q'/'run_ottawa.py'
if hashlib.sha256(Q_SOURCE.read_bytes()).hexdigest() != FROZEN_Q_SHA256:
    raise ValueError('Frozen Phase VII-Q source integrity failed')
sys.path.insert(0, str(Q_SOURCE.parent))
import run_ottawa as q

FEATURES = ('fft', 'hybrid_no_rpm', 'hybrid', 'hybrid_bank')
UNKNOWN_FEATURES = ('fft', 'hybrid_no_rpm', 'hybrid')
NOVELTIES = ('knn', 'centroid', 'class_ratio')
SNRS = ('clean2', 'noisy20', 'noisy10')


def clf(X, y):
    """Fixed model; no hyperparameter tuning against heldout bearings."""
    model = make_pipeline(StandardScaler(), SVC(C=2, gamma='scale', class_weight='balanced'))
    model.fit(np.stack(X), np.asarray(y))
    return model


def feats(rows, key, view='feat_10s'):
    return np.stack([r[view][key] for r in rows])


def evaluate_two_stage(records, subset, feature):
    if subset not in ('all', 'loadmatched'):
        raise ValueError('unknown subset')
    eligible = [r for r in records if subset == 'all' or r['bearing_id'] not in set(range(11,16))]
    cls = q.CLASSES if subset == 'all' else ['healthy','inner','outer','cage']
    details = []
    for bid in sorted({r['bearing_id'] for r in eligible}):
        tr, te = q.split_for_bearing(eligible, bid)
        y = [q.FAMILIES[r['family']] for r in tr]
        basic = clf(feats(tr, feature), y)
        gate = clf(feats(tr, feature), ['healthy' if r['stage']==0 else 'abnormal' for r in tr])
        ft_tr = [r for r in tr if r['stage']>0]
        typ = clf(feats(ft_tr,feature),[q.FAMILIES[r['family']] for r in ft_tr])
        a = basic.predict(feats(te,feature));g = gate.predict(feats(te,feature));f = typ.predict(feats(te,feature))
        for r,pb,pg,pf in zip(te,a,g,f):
            details.append(dict(bearing_id=bid, stage=r['stage'], file=r['name'], truth=q.FAMILIES[r['family']],
                                direct=str(pb), gate=str(pg),two_stage='healthy' if pg=='healthy' else str(pf)))
    results = {}
    for key in ('direct','two_stage'):
        actual=[r['truth'] for r in details]; pred=[r[key] for r in details]
        results[key] = dict(correct=sum(a==b for a,b in zip(actual,pred)), n=len(details),
                            macro_f1=float(f1_score(actual,pred,labels=cls,average='macro',zero_division=0)),
                            healthy_false_alarm=sum(r['truth']=='healthy' and r[key]!='healthy' for r in details),
                            fault_to_healthy=sum(r['truth']!='healthy' and r[key]=='healthy' for r in details),
                            confusion=confusion_matrix(actual,pred,labels=cls).tolist())
    gtruth=['healthy' if r['truth']=='healthy' else 'abnormal' for r in details]
    gpred=[r['gate'] for r in details]
    results['gate']=dict(correct=sum(a==b for a,b in zip(gtruth,gpred)),n=len(details),
                          sensitivity=sum(a==b=='abnormal' for a,b in zip(gtruth,gpred))/sum(a=='abnormal' for a in gtruth),
                          healthy_false_alarm=sum(a=='healthy' and b=='abnormal' for a,b in zip(gtruth,gpred)),
                          confusion=confusion_matrix(gtruth,gpred,labels=['healthy','abnormal']).tolist())
    return results, details


def novelty_distance(ref, query, labels, method):
    if method == 'knn':
        return np.min(cdist(query,ref),axis=1)
    if method in ('centroid','class_ratio'):
        arr=np.asarray(labels)
        centers=np.stack([np.mean(ref[arr==name],axis=0) for name in sorted(set(labels))])
        distances=np.sort(cdist(query,centers),axis=1)
        if method == 'centroid':
            return distances[:,0]
        return distances[:,0]/np.maximum(distances[:,1],1e-12)
    raise ValueError('unknown novelty method')


def evaluate_unknown(records, feature, novelty):
    """Family withhold. Threshold uses ONLY crossfitted known-fault scores.

    Calibration's known rejection rate is in-sample wrt the selection of its
    threshold, so must NOT be presented as a validated false rejection rate.
    """
    outputs={}; predictions=[]
    for unknown_class in ('I','O','B','C'):
        withheld={r['bearing_id'] for r in records if r['family']==unknown_class and r['stage']>0}
        known=[r for r in records if r['bearing_id'] not in withheld]
        unseen=[r for r in records if r['bearing_id'] in withheld]
        known_fault=[r for r in known if r['stage']>0]
        cv_scores=[]
        for bid in sorted({r['bearing_id'] for r in known_fault}):
            train=[r for r in known_fault if r['bearing_id']!=bid]
            test=[r for r in known_fault if r['bearing_id']==bid]
            scaler=StandardScaler().fit(feats(train,feature))
            ref=scaler.transform(feats(train,feature))
            query=scaler.transform(feats(test,feature))
            cv_scores.extend(novelty_distance(ref,query,[r['family'] for r in train],novelty).tolist())
        threshold=float(np.quantile(cv_scores,.95))
        gate=clf(feats(known,feature), ['healthy' if r['stage']==0 else 'abnormal' for r in known])
        gate_pred=gate.predict(feats(unseen,feature))
        scaler=StandardScaler().fit(feats(known_fault,feature))
        reference=scaler.transform(feats(known_fault,feature))
        query=scaler.transform(feats(unseen,feature))
        distances=novelty_distance(reference,query,[r['family'] for r in known_fault],novelty)
        rejects=distances>threshold
        is_abnormal=gate_pred=='abnormal'
        output=dict(unknown_rejected=sum(bool(a and b) for a,b,r in zip(rejects,is_abnormal,unseen) if r['stage']>0),
                    unknown_total=10,gate_detected_unknown=sum(a=='abnormal' for a,r in zip(gate_pred,unseen) if r['stage']>0),
                    healthy_alarm=sum(a=='abnormal' for a,r in zip(gate_pred,unseen) if r['stage']==0),
                    healthy_unknown=sum(bool(a and b) for a,b,r in zip(rejects,is_abnormal,unseen) if r['stage']==0),
                    known_calibration_rejected=sum(s>threshold for s in cv_scores),
                    known_calibration_total=len(cv_scores),threshold=threshold)
        outputs[unknown_class]=output
        for r,s,a,b in zip(unseen,distances,is_abnormal,rejects):
            predictions.append(dict(feature=feature,novelty=novelty,unseen_fault=unknown_class,
                                    specimen=r['bearing_id'],stage=r['stage'],file=r['name'],
                                    gate_abnormal=bool(a),novelty_score=float(s),cutoff=threshold,
                                    novelty_reject=bool(b),end_to_end_unknown=bool(a and b)))
    return outputs,predictions


def prepare_noise(records):
    """Fixed noise per original file; train is ALWAYS clean and grouped by bearing.

    Gaussian noise is synthetic *interference* added to measured microphone
    signals. It is not additional independent machine recording evidence.
    """
    for r in records:
        original=r['audio'][:q.N]
        rng=np.random.default_rng(int(hashlib.sha256(r['name'].encode()).hexdigest()[:16],16))
        noise=rng.standard_normal(q.N);noise /= np.std(noise)
        signal_rms=float(np.sqrt(np.mean((original-np.mean(original))**2)))
        r['clean2'] = q.clip_features(original)
        for snr in (20,10):
            pert=original+noise*(signal_rms/(10**(snr/20)))
            r['noisy'+str(snr)] = q.clip_features(pert)
    return records


def noise_trial(records, feature, snr):
    details=[]
    for bid in sorted({r['bearing_id'] for r in records}):
        tr,te=q.split_for_bearing(records,bid)
        model=clf(feats(tr,feature,'clean2'),[q.FAMILIES[r['family']] for r in tr])
        guesses=model.predict(feats(te,feature,snr))
        for r,p in zip(te,guesses):
            details.append(dict(file=r['name'],bearing_id=bid,truth=q.FAMILIES[r['family']],pred=str(p)))
    actual=[r['truth'] for r in details];pred=[r['pred'] for r in details]
    result=dict(correct=sum(a==b for a,b in zip(actual,pred)),n=len(details),
                macro_f1=float(f1_score(actual,pred,labels=q.CLASSES,average='macro',zero_division=0)),
                false_alarms=sum(a=='healthy' and b!='healthy' for a,b in zip(actual,pred)),
                missed_anomalies=sum(a!='healthy' and b=='healthy' for a,b in zip(actual,pred)),
                confusion=confusion_matrix(actual,pred,labels=q.CLASSES).tolist())
    return result,details


def spectral_flatness_proxy(feat):
    """Geometric / arithmetic mean of 28 log-frequency bands (not exact SFM)."""
    p=np.maximum(10**np.asarray(feat['fft'],dtype=float),1e-20)
    return float(np.exp(np.mean(np.log(p)))/np.mean(p))


def quality_trial(records, feature, condition):
    outcomes=[]
    for bid in sorted({r['bearing_id'] for r in records}):
        tr,te=q.split_for_bearing(records,bid)
        cutoff=float(np.quantile([spectral_flatness_proxy(r['clean2']) for r in tr],.95))
        model=clf(feats(tr,feature,'clean2'),[q.FAMILIES[r['family']] for r in tr])
        guesses=model.predict(feats(te,feature,condition))
        for r,p in zip(te,guesses):
            outcomes.append(dict(file=r['name'],bearing_id=bid,truth=q.FAMILIES[r['family']],pred=str(p),
                                 rejected_quality=spectral_flatness_proxy(r[condition])>cutoff, cutoff=cutoff))
    accepted=[r for r in outcomes if not r['rejected_quality']]
    metrics=dict(coverage=len(accepted),total=len(outcomes),
                 correct_accept=sum(r['truth']==r['pred'] for r in accepted),
                 accuracy_accept=sum(r['truth']==r['pred'] for r in accepted)/max(1,len(accepted)),
                 healthy_accept=sum(r['truth']=='healthy' for r in accepted),
                 healthy_false_alarms_accept=sum(r['truth']=='healthy' and r['pred']!='healthy' for r in accepted),
                 fault_accept=sum(r['truth']!='healthy' for r in accepted),
                 fault_correct_accept=sum(r['truth']==r['pred'] for r in accepted if r['truth']!='healthy'),
                 abstained=sum(r['rejected_quality'] for r in outcomes))
    return metrics,outcomes


def bootstrap_paired(closed_preds,noise_clean,noise10,iterations=10_000,seed=20261220):
    rng=np.random.default_rng(seed)
    ids=sorted(set(r['bearing_id'] for r in closed_preds))
    cb={i:[r for r in closed_preds if r['bearing_id']==i] for i in ids}
    nb={i:[r for r in noise_clean if r['bearing_id']==i] for i in ids}
    nn={i:[r for r in noise10 if r['bearing_id']==i] for i in ids}
    deltas_noise=[];deltas_stage=[]
    for _ in range(iterations):
        sampled=rng.choice(ids,size=len(ids),replace=True)
        clean=np.mean([r['truth']==r['pred'] for i in sampled for r in nb[i]])
        noisy=np.mean([r['truth']==r['pred'] for i in sampled for r in nn[i]])
        direct=np.mean([r['truth']==r['direct'] for i in sampled for r in cb[i]])
        staged=np.mean([r['truth']==r['two_stage'] for i in sampled for r in cb[i]])
        deltas_noise.append(noisy-clean);deltas_stage.append(staged-direct)
    return dict(group_count=len(ids),iterations=iterations,seed=seed,
                noise10_minus_clean_pp=(np.quantile(deltas_noise,[.025,.975])*100).tolist(),
                two_stage_minus_direct_pp=(np.quantile(deltas_stage,[.025,.975])*100).tolist())


def execute(records, output:Path):
    output.mkdir(parents=True,exist_ok=True)
    prepare_noise(records)
    q.featurize(records)
    # Do not treat this as independently selected benchmark; candidate methods
    # have already been investigated against this same dataset.
    closed={}; closed_pred={}
    for subset in ('all','loadmatched'):
        for feat in FEATURES:
            name=subset+'__'+feat
            closed[name],closed_pred[name]=evaluate_two_stage(records,subset,feat)
    open_set={}; open_pred=[]
    for feat in UNKNOWN_FEATURES:
        for novelty in NOVELTIES:
            name=feat+'__'+novelty
            open_set[name], pred=evaluate_unknown(records,feat,novelty)
            open_pred.extend(pred)
    noise={}; noise_pred={}; quality={}
    for feat in ('fft','hybrid','hybrid_bank'):
        noise[feat]={};noise_pred[feat]={};quality[feat]={}
        for snr in SNRS:
            noise[feat][snr],noise_pred[feat][snr]=noise_trial(records,feat,snr)
            quality[feat][snr],_=quality_trial(records,feat,snr)
    boot=bootstrap_paired(closed_pred['all__hybrid'],noise_pred['hybrid']['clean2'],noise_pred['hybrid']['noisy10'])
    suite=dict(closed=closed,unknown=open_set,noise=noise,quality=quality,bootstrap=boot,
               protocol={'dataset_doi':q.DOI,'n_original_recordings':len(records),
                'n_physical_bearings':len({r['bearing_id'] for r in records}),
                'channel':'microphone only, column 2','train_test_split':'whole physical bearing',
                'training':'clean audio, SVC C=2, gamma=scale, class_weight=balanced',
                'noise':'deterministic Gaussian added only at test time at SNR=20 or 10 dB',
                'unknown_class':'withhold entire fault family and its physical bearing IDs',
                'calibration':'95th percentile from known-only LOBO crossfitting; heuristic, no conformal guarantee',
                'model_selection':'exploratory, Ottawa used to examine candidates; not pristine final holdout',
                'explicit_limitations':['common test rig and microphone','load confound for ball defect',
                 'unknown-fault rejection unreliable','single source recording per bearing-stage']})
    (output/'measured_reproduction.json').write_text(json.dumps(suite,indent=2))
    (output/'closed_predictions.json').write_text(json.dumps(closed_pred,indent=2))
    (output/'unknown_predictions.json').write_text(json.dumps(open_pred,indent=2))
    (output/'noise_predictions.json').write_text(json.dumps(noise_pred,indent=2))
    (output/'source_checksums.json').write_text(json.dumps([
        {k:r[k] for k in ('name','bearing_id','family','stage','sha256','metadata_rpm','metadata_load')}
        for r in records],indent=2))
    for n,d in [('closed',closed),('unknown',open_set),('noise',noise),('quality',quality)]:
        print(n, json.dumps({key:({k:v['correct'] for k,v in value.items()} if n=='noise' else None)
                                for key,value in d.items()} if n=='noise' else list(d.keys())))
    print('saved',output)
    return suite


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--archive',type=Path,help='Optional existing official 3.2 GB Ottawa v5 ZIP')
    ap.add_argument('--output',type=Path,default=Path('results/reproduced'))
    args=ap.parse_args()
    sess,verified=q.source_metadata()
    if args.archive:
        from zipfile import ZipFile
        with ZipFile(args.archive) as archive:
            records=q.load_recordings(archive,verified)
    else:
        from remotezip import RemoteZip
        with RemoteZip(q.SOURCE,session=sess) as archive:
            records=q.load_recordings(archive,verified)
    assert len(records)==60
    execute(records,args.output)


if __name__=='__main__':
    main()
