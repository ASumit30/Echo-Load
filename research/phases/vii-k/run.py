import os
for k in ['OPENBLAS_NUM_THREADS','OMP_NUM_THREADS','MKL_NUM_THREADS']:os.environ[k]='1'
import argparse, hashlib, json, sys, zipfile
from pathlib import Path
import numpy as np,pandas as pd
from sklearn.metrics import roc_auc_score
from calibration import *
sys.path.insert(0,str(Path(__file__).parent/'frozen'))
import bench

def main(corpus,out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    assert hashlib.file_digest(open(corpus,'rb'),'sha256').hexdigest()=='a2343e930b17c7dfd3cca1e0a3733ccf847bf8d27711c2c0734444c7b24c8d41'
    all_metrics=[]; all_predictions=[]; all_development=[]; all_checks=[]
    root=Path(__file__).parent/'frozen'
    for duration,folder in [(2,'dcase'),(10,'full')]:
        os.environ['FULL']=str(int(duration==10))
        inv=pd.read_csv(root/folder/'inventory.csv')
        old=pd.read_csv(root/folder/'scores.csv')
        oldmetrics=pd.read_csv(root/folder/'metrics.csv')
        features=[]
        with zipfile.ZipFile(corpus) as z:
            manifest={a['path']:a for a in json.loads(z.read('acquisition.json'))}
            for a in inv.itertuples():
                raw=z.read('raw/'+a.path)
                assert hashlib.sha256(raw).hexdigest()==a.sha==manifest[a.path]['sha256']
                features.append(bench.extract(raw)[0])
        V=np.array(features);assert inv.sha.is_unique
        for family,g in inv.groupby('family'):
            for unit in sorted(g.unit.unique()):
                parts=[g.index[(g.unit!=unit)&(g.role==r)] for r in ['fit','norm','cal']]+[g.index[(g.unit==unit)&(g.role=='test')]]
                n,b,c=np.cumsum(list(map(len,parts[:3])));idx=np.concatenate(parts)
                assert len(np.unique(idx))==len(idx) and not inv.loc[idx[:c],'y'].any()
                test=inv.loc[parts[-1]]; y=test.y.to_numpy()
                v=V[idx]; raw=np.column_stack([bench.knn(v[:,:5],n),bench.knn(v[:,5:],n)])
                ref,cal,t=raw[:b-n],raw[b-n:c-n],raw[c-n:]
                assert len(ref)==len(cal)==12
                transforms={'frozen':frozen,'extended_rank':extended_rank,'robust_log':robust_log}
                for j,sp in enumerate(['H','E']):
                    orig=old[(old.unit==unit)&(old.method==sp+'_raw')].set_index('sha').loc[test.sha,'score'].to_numpy()
                    np.testing.assert_allclose(t[:,j],orig,rtol=1e-10,atol=1e-10)
                for name,fn in transforms.items():
                    s=np.column_stack([fn(ref[:,j],raw[:,j]) for j in range(2)]).max(axis=1)
                    sc=s[b-n:c-n]; st=s[c-n:]
                    threshold=float(np.quantile(sc,.95,method='higher'))
                    if name=='frozen':
                        orig=old[(old.unit==unit)&(old.method=='ELAAF')].set_index('sha').loc[test.sha]
                        np.testing.assert_allclose(st,orig.score,rtol=1e-10,atol=1e-10)
                        np.testing.assert_array_equal(st>threshold,orig.alarm)
                        prev=oldmetrics[(oldmetrics.unit==unit)&(oldmetrics.method=='ELAAF')].iloc[0]
                        np.testing.assert_allclose(threshold,prev.threshold,rtol=1e-10,atol=1e-10)
                        all_checks.append(dict(duration=duration,unit=unit,raw_scores_match=True,fusion_scores_match=True,threshold_match=True,alarms_match=True))
                    for role,ss,rr,indices in [('norm',s[:b-n],ref,parts[1]),('cal',sc,cal,parts[2])]:
                        for score,r,ix in zip(ss,rr,indices):
                            all_development.append(dict(duration=duration,unit=unit,method=name,role=role,sha=inv.loc[ix,'sha'],H_raw=r[0],E_raw=r[1],score=score))
                    policies={'legacy_max':(threshold,st>threshold),'conformal_10':(conformal_cutoff(sc,.10),p_values(sc,st)<=.10),'conformal_05':(conformal_cutoff(sc,.05),p_values(sc,st)<=.05)}
                    if name=='frozen': policies['diagnostic_ge']=(threshold,st>=threshold)
                    for policy,(thr,alarms) in policies.items():
                        all_metrics.append(dict(duration=duration,unit=unit,method=name,policy=policy,threshold=thr,cal_n=len(sc),norm_n=len(ref),cal_at_ceiling=int(np.sum(sc==np.log(len(ref)+1))) if name=='frozen' else None,auc=roc_auc_score(y,st),pauc=roc_auc_score(y,st,max_fpr=.1),levels=len(np.unique(st)),hits=int(alarms[y==1].sum()),false_alarms=int(alarms[y==0].sum()),positives=int(y.sum()),negatives=int((y==0).sum()),finite_threshold=np.isfinite(thr)))
                        for sha,yy,ss,aa,pp,rr in zip(test.sha,y,st,alarms,p_values(sc,st),t):
                            all_predictions.append(dict(duration=duration,unit=unit,method=name,policy=policy,sha=sha,y=yy,score=ss,alarm=aa,pvalue=pp,H_raw=rr[0],E_raw=rr[1]))
        print('verified',duration,'seconds',flush=True)
    m=pd.DataFrame(all_metrics); m.to_csv(out/'folds.csv',index=False)
    pd.DataFrame(all_predictions).to_csv(out/'predictions.csv',index=False)
    pd.DataFrame(all_development).to_csv(out/'development_scores.csv',index=False)
    pd.DataFrame(all_checks).to_csv(out/'replay_checks.csv',index=False)
    s=m.groupby(['duration','method','policy']).agg(auc=('auc','mean'),pauc=('pauc','mean'),levels=('levels','mean'),hits=('hits','sum'),false_alarms=('false_alarms','sum'),positives=('positives','sum'),negatives=('negatives','sum'),finite_folds=('finite_threshold','sum')).reset_index()
    s.to_csv(out/'summary.csv',index=False);print(s.to_string(index=False))
    rng=np.random.default_rng(42); paired=[]
    for duration in [2,10]:
        a=m[(m.duration==duration)&(m.policy=='legacy_max')].pivot(index='unit',columns='method',values='auc')
        ids=np.column_stack([rng.choice(np.where(a.index.str.startswith(f))[0],(20000,4)) for f in ['fan','pump']])
        for method in ['extended_rank','robust_log']:
            d=(a[method]-a.frozen).to_numpy();lo,hi=np.quantile(d[ids].mean(1),[.025,.975])
            paired.append(dict(duration=duration,method=method,delta=d.mean(),lo=lo,hi=hi,wins=int((d>0).sum()),ties=int((d==0).sum())))
    pd.DataFrame(paired).to_csv(out/'paired_auc.csv',index=False)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('corpus');p.add_argument('--out',default='results');a=p.parse_args();main(a.corpus,a.out)
