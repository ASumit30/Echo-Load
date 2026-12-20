"""Echo-Load VII-O: controlled RPM-uncertainty experiments on VII-N synthetic generator.
The source VII-N generator is imported unchanged; no real-data validation claimed.
"""
import csv, json, sys
from pathlib import Path
import numpy as np
import scipy
import sklearn
from sklearn.svm import SVC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score, balanced_accuracy_score, accuracy_score, confusion_matrix

ROOT=Path(__file__).resolve().parent
sys.path.insert(0,str(ROOT/'phase_vii_n_original'))
from benchmark import FS, N, CLASSES, orders, synth, spectra, bands, physics

SEEDS=(101,202,303)
# If fr_obs = fr_true*(1+delta), delta in [-0.08, +0.08], then
# true fr lies in [fr_obs/1.08, fr_obs/0.92]. These are design bounds,
# not learned from held-out labels or the true shaft frequency.
ERROR_LIMIT=0.08
RPM_GRID=np.linspace(1/(1+ERROR_LIMIT),1/(1-ERROR_LIMIT),9)

def refine_rpm_from_spectrum(f,power,fr_observed,uncertainty=ERROR_LIMIT):
    """Acoustically refine a prior shaft-speed interval using its strongest 1x peak.

    Requires an approximate frequency prior. Not a fully tacholess estimator.
    No fault labels or true RPM are consumed by this function.
    """
    lo=fr_observed/(1+uncertainty)
    hi=fr_observed/(1-uncertainty)
    mask=np.flatnonzero((f>=lo)&(f<=hi))
    if len(mask)==0:
        return float(fr_observed), 0.0
    vals=power[mask]
    if not np.isfinite(vals).all() or float(np.max(vals))<=1e-12:
        return float(fr_observed), 0.0
    i=int(mask[np.argmax(vals)])
    # Parabolic peak interpolation applied to log-power (local only).
    fpeak=float(f[i]);
    if 0<i<len(f)-1:
        y=np.log(np.maximum(power[i-1:i+2],1e-12))
        curvature=y[0]-2*y[1]+y[2]
        if abs(curvature)>1e-12:
            offset=np.clip(.5*(y[0]-y[2])/curvature,-.5,.5)
            fpeak+=float(offset*(f[i+1]-f[i]))
    # Local prominence is diagnostic metadata; not yet a calibrated confidence.
    prominence=float(power[i]/(np.median(vals)+1e-12))
    return float(np.clip(fpeak,lo,hi)),prominence

def bank_features(f,env,fr_observed,geom):
    """Fixed uncertainty grid. Pool features without consulting true RPM."""
    values=np.array([physics(f,env,fr_observed*factor,geom) for factor in RPM_GRID])
    # Across-grid maximum can inflate noise matches; top-two pooling reduces
    # single-bin artifacts, but does not guarantee suppression of interference.
    return np.sort(values,axis=0)[-2:].mean(axis=0)

def notch_fundamental(x,fr):
    """Held-out-only ablation removing a narrow band around true shaft tone.

    The generator's true shaft speed is used only to manipulate the *test
    signal*; models never receive that truth at inference.
    """
    frequency=np.fft.rfftfreq(len(x),1/FS)
    z=np.fft.rfft(x)
    z[np.abs(frequency-fr)<=1.25]=0
    return np.fft.irfft(z,n=len(x))

def ablated_features(x,fr_observed,geom,fr_true):
    """Compute features after test-only removal of 1x shaft tonal evidence."""
    xx=notch_fundamental(x,fr_true)
    f,p,e=spectra(xx)
    a=bands(f,p,np.geomspace(10,4000,49))
    b=np.concatenate([bands(f,z,np.geomspace(3,600,33)) for z in e])
    qb=bank_features(f,e,fr_observed,geom)
    refined,prom=refine_rpm_from_spectrum(f,p,fr_observed)
    qr=physics(f,e,refined,geom)
    qp=physics(f,e,fr_observed,geom)
    return a,b,qp,qb,qr,refined

def build_one(rng,fr,geom,y,stress):
    x=synth(rng,fr,geom,y,stress)
    f,p,e=spectra(x)
    a=bands(f,p,np.geomspace(10,4000,49))
    b=np.concatenate([bands(f,z,np.geomspace(3,600,33)) for z in e])
    # Match VII-N RNG exactly: one independently drawn +/-8% error per recording.
    fr_observed=fr*(1+rng.uniform(-ERROR_LIMIT,ERROR_LIMIT))
    q_true=physics(f,e,fr,geom)
    q_bad=physics(f,e,fr_observed,geom)
    q_bank=bank_features(f,e,fr_observed,geom)
    fr_refined,prom=refine_rpm_from_spectrum(f,p,fr_observed)
    q_refined=physics(f,e,fr_refined,geom)
    return (a,b,q_true,q_bad,q_bank,q_refined,fr_observed,fr_refined,prom),x

MODELS=[
 ('FFT_SVM','fft'),('Envelope_SVM','envelope'),
 ('Physics_SVM_oracle_RPM','oracle'),('Physics_SVM_perturbed_RPM','perturbed'),
 ('Hybrid_oracle_RPM','hybrid_oracle'),('Hybrid_perturbed_RPM','hybrid_perturbed'),
 ('Physics_SVM_bank_RPM','bank'),('Hybrid_bank_RPM','hybrid_bank'),
 ('Physics_SVM_refined_RPM','refined'),('Hybrid_refined_RPM','hybrid_refined'),
]

def main():
    rows=[];preds=[];rpm_rows=[];ablation_rows=[]
    for seed in SEEDS:
        rng=np.random.default_rng(seed)
        samples=[];Y=[];G=[];stresslist=[]; frs=[]; abl_samples=[]
        for g in range(8):
            geom=(int(rng.integers(7,11)),rng.uniform(.19,.32),rng.uniform(0,.35))
            center=rng.uniform(18,48)
            for stress in [False,True]:
                for y in range(5):
                    for rep in range(6):
                        fr=center*rng.uniform(.85,1.15)
                        z,x=build_one(rng,fr,geom,y,stress)
                        if g>=5:
                            abl_samples.append(ablated_features(x,z[6],geom,fr))
                        samples.append(z);Y.append(y);G.append(g);stresslist.append(stress);frs.append(fr)
        Y=np.asarray(Y);G=np.asarray(G);S=np.asarray(stresslist);frs=np.asarray(frs)
        feats=list(map(np.asarray,zip(*samples)))
        a,b,qo,qp,qbank,qref,fr_obs,fr_ref,prom=feats
        matrices={'fft':a,'envelope':b,'oracle':qo,'perturbed':qp,
                  'hybrid_oracle':np.c_[a,b,qo], 'hybrid_perturbed':np.c_[a,b,qp],
                  'bank':qbank,'hybrid_bank':np.c_[a,b,qbank],
                  'refined':qref,'hybrid_refined':np.c_[a,b,qref]}
        tr=G<5
        aa,bb,aqp,aqbank,aqref,afr=map(np.asarray,zip(*abl_samples))
        abl_matrices={
            'envelope':bb,
            'hybrid_perturbed':np.c_[aa,bb,aqp],
            'hybrid_bank':np.c_[aa,bb,aqbank],
            'hybrid_refined':np.c_[aa,bb,aqref],
        }
        for stress in (False,True):
            te=(~tr)&(S==stress)
            for idx in np.flatnonzero(te):
                rpm_rows.append(dict(seed=seed,group=int(G[idx]),stress=stress,
                    true_hz=frs[idx],prior_hz=fr_obs[idx],refined_hz=fr_ref[idx],
                    prior_error_pct=100*abs(fr_obs[idx]/frs[idx]-1),
                    refined_error_pct=100*abs(fr_ref[idx]/frs[idx]-1),
                    peak_prominence=prom[idx]))
        for name,feat_key in MODELS:
            feat=matrices[feat_key]
            assert np.isfinite(feat).all(),name
            model=make_pipeline(StandardScaler(),SVC(C=2,gamma='scale',class_weight='balanced'))
            model.fit(feat[tr],Y[tr])
            if feat_key in abl_matrices:
                ablated=abl_matrices[feat_key]
                # The ablated samples are in the same order as G>=5.
                assert len(ablated)==sum(~tr)
                for stress in (False,True):
                    zmask=S[~tr]==stress
                    p_abl=model.predict(ablated[zmask])
                    y_abl=Y[~tr][zmask]
                    ablation_rows.append(dict(seed=seed,model=name,stress=stress,n=len(y_abl),
                        macro_f1=float(f1_score(y_abl,p_abl,average='macro')),
                        balanced_accuracy=float(balanced_accuracy_score(y_abl,p_abl)),
                        accuracy=float(accuracy_score(y_abl,p_abl)),
                        confusion=confusion_matrix(y_abl,p_abl,labels=range(5)).tolist(),
                        median_rpm_error_pct=float(np.median(100*abs(afr[zmask]/frs[~tr][zmask]-1)))))
            for stress in (False,True):
                te=(~tr)&(S==stress);yp=model.predict(feat[te]);yt=Y[te]
                row=dict(seed=seed,model=name,stress=stress,n=int(sum(te)),
                    macro_f1=float(f1_score(yt,yp,average='macro')),
                    balanced_accuracy=float(balanced_accuracy_score(yt,yp)),
                    accuracy=float(accuracy_score(yt,yp)),
                    confusion=confusion_matrix(yt,yp,labels=range(5)).tolist())
                rows.append(row)
                preds.extend(dict(seed=seed,model=name,stress=stress,group=int(g),
                    actual=CLASSES[y],predicted=CLASSES[z]) for g,y,z in zip(G[te],yt,yp))
    def dump_csv(name,data):
        with (ROOT/name).open('w',newline='') as h:
            w=csv.DictWriter(h,fieldnames=list(data[0]));w.writeheader();w.writerows(data)
    dump_csv('predictions.csv',preds);dump_csv('rpm_predictions.csv',rpm_rows)
    def summ(data):
        return {key:{'mean':float(np.mean([z[key] for z in data])),'std':float(np.std([z[key] for z in data],ddof=1))} for key in ('macro_f1','balanced_accuracy','accuracy')}
    summaries={name:{str(stress):summ([r for r in rows if r['model']==name and r['stress']==stress]) for stress in (False,True)} for name,_ in MODELS}
    report={'protocol':{'seeds':SEEDS,'samples':1440,'train':900,'test':540,'classes':CLASSES,
        'rpm_error_prior':'+/-8% per recording, uniform; shared VII-N errors','rpm_grid':list(map(float,RPM_GRID)),
        'physical_configs_per_seed':8,'train_groups':[0,1,2,3,4], 'test_groups':[5,6,7],
        'simulated_groups_not_independent_machine_test':True},
        'versions':{'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__},
        'summaries':summaries,'rows':rows,'ablation_rows':ablation_rows,'rpm_summary':{str(stress):{
            'n':len(q:=[z for z in rpm_rows if z['stress']==stress]),
            'median_prior_error_pct':float(np.median([x['prior_error_pct'] for x in q])),
            'median_refined_error_pct':float(np.median([x['refined_error_pct'] for x in q])),
            'p90_refined_error_pct':float(np.percentile([x['refined_error_pct'] for x in q],90)),
            'refined_within_2pct':float(np.mean([x['refined_error_pct']<=2 for x in q])),
          } for stress in (False,True)}}
    (ROOT/'results.json').write_text(json.dumps(report,indent=2))
    for name,_ in MODELS:
        print(f'{name:31s} clean={summaries[name]["False"]["macro_f1"]["mean"]:.4f} stress={summaries[name]["True"]["macro_f1"]["mean"]:.4f}')
    print('RPM summary:',json.dumps(report['rpm_summary']))
    print('Ablation:')
    for name in [n for n,_ in MODELS if n in {r['model'] for r in ablation_rows}]:
        print(name, [(s,round(float(np.mean([r['macro_f1'] for r in ablation_rows if r['model']==name and r['stress']==s])),4)) for s in (False,True)])
    return report

if __name__=='__main__':main()
