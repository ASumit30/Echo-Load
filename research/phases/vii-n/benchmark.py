import numpy as np, scipy, sklearn, json, csv
from scipy.signal import butter,sosfilt,hilbert
from sklearn.svm import SVC
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.metrics import f1_score,balanced_accuracy_score,confusion_matrix
from pathlib import Path
FS=8192; N=FS*2; CLASSES=['healthy','outer_race','inner_race','ball','cage']; ROOT=Path(__file__).parent

def orders(n,r,angle):
 c=r*np.cos(angle); return np.array([n/2*(1-c),n/2*(1+c),(1-c*c)/(2*r),(1-c)/2])

def synth(rng,fr,geom,label,stress):
 t=np.arange(N)/FS; x=.4*np.sin(2*np.pi*fr*t+rng.uniform(0,6.28))+.15*np.sin(4*np.pi*fr*t)+.13*np.sin(2*np.pi*100*t)
 x+=rng.normal(0,.24 if not stress else .55,N)
 if label:
  rate=fr*orders(*geom)[label-1]; times=np.arange(rng.uniform(0,1/rate),2,1/rate); times+=rng.normal(0,.025/rate if not stress else .10/rate,len(times)); impulses=np.zeros(N); idx=np.clip((times*FS).astype(int),0,N-1); amp=rng.uniform(.65,1.35,len(idx))*rng.uniform(.6,1.4)*(1 if not stress else .65)
  if label in (2,3): amp*=1+.5*np.sin(2*np.pi*fr*times)
  np.add.at(impulses,idx,amp); tt=np.arange(240)/FS; resonance=rng.uniform(1100,2900); kernel=np.exp(-tt*rng.uniform(180,350))*np.sin(2*np.pi*resonance*tt); x+=np.convolve(impulses,kernel,'full')[:N]
 if stress:
  # unrelated periodic impact train, including potential competing fault orders
  rate=fr*rng.uniform(.4,6); imp=np.zeros(N); ix=(np.arange(rng.uniform(0,1/rate),2,1/rate)*FS).astype(int); np.add.at(imp,ix,rng.uniform(.2,.65,len(ix))); tt=np.arange(180)/FS; x+=np.convolve(imp,np.exp(-tt*240)*np.sin(2*np.pi*1800*tt),'full')[:N]
 return x

def spectra(x):
 w=np.hanning(N); f=np.fft.rfftfreq(N,1/FS); raw=abs(np.fft.rfft((x-x.mean())*w))**2
 envs=[]
 for lo,hi in [(800,1600),(1600,2400),(2400,3500)]:
  z=sosfilt(butter(3,[lo,hi],fs=FS,btype='bandpass',output='sos'),x); e=abs(hilbert(z)); envs.append(abs(np.fft.rfft((e-e.mean())*w))**2)
 return f,raw,np.array(envs)

def bands(f,p,edges):
 return np.array([np.log1p(np.mean(p[(f>=a)&(f<b)])) for a,b in zip(edges[:-1],edges[1:])])

def physics(f,env,fr,geom):
 scores=[]
 for o in orders(*geom):
  vals=[]
  for p in env:
   hs=[]
   for h in range(1,4):
    target=o*fr*h; tol=max(1.0,target*.025); delta=abs(f-target); near=p[delta<=tol]; bg=p[(delta>tol)&(delta<=max(5,4*tol))]; hs.append(np.log1p(near.max()/(np.median(bg)+1e-9)) if len(near) and len(bg) else 0)
   vals.append(np.average(hs,weights=[1,.6,.4]))
  scores.extend(vals)
 return np.array(scores)

def main():
 rows=[]; preds=[]
 for seed in [101,202,303]:
  rng=np.random.default_rng(seed); X=[]; Y=[]; G=[]; stresslist=[]
  for g in range(8):
   geom=(int(rng.integers(7,11)),rng.uniform(.19,.32),rng.uniform(0,.35)); center=rng.uniform(18,48)
   for stress in [False,True]:
    for y in range(5):
     for rep in range(6):
      fr=center*rng.uniform(.85,1.15); x=synth(rng,fr,geom,y,stress); f,p,e=spectra(x); a=bands(f,p,np.geomspace(10,4000,49)); b=np.concatenate([bands(f,z,np.geomspace(3,600,33)) for z in e]); q=physics(f,e,fr,geom); qerr=physics(f,e,fr*(1+rng.uniform(-.08,.08)),geom); X.append([a,b,q,qerr]); Y.append(y); G.append(g); stresslist.append(stress)
  Y=np.array(Y); G=np.array(G); S=np.array(stresslist); a,b,q,qe=map(np.array,zip(*X)); tr=G<5
  for name,feat in [('FFT_SVM',a),('Envelope_SVM',b),('Physics_SVM_oracle_RPM',q),('Physics_SVM_perturbed_RPM',qe),('Hybrid_oracle_RPM',np.c_[a,b,q]),('Hybrid_perturbed_RPM',np.c_[a,b,qe])]:
   model=make_pipeline(StandardScaler(),SVC(C=2,gamma='scale',class_weight='balanced')); model.fit(feat[tr],Y[tr]);
   for stress in [False,True]:
    te=(~tr)&(S==stress); yp=model.predict(feat[te]); yt=Y[te]; rows.append(dict(seed=seed,model=name,stress=stress,n=len(yt),macro_f1=f1_score(yt,yp,average='macro'),balanced_accuracy=balanced_accuracy_score(yt,yp),confusion=confusion_matrix(yt,yp,labels=range(5)).tolist())); preds.extend(dict(seed=seed,model=name,stress=stress,group=int(g),actual=CLASSES[y],predicted=CLASSES[z]) for g,y,z in zip(G[te],yt,yp))
 out={'versions':{'numpy':np.__version__,'scipy':scipy.__version__,'sklearn':sklearn.__version__},'rows':rows}; (ROOT/'results.json').write_text(json.dumps(out,indent=2));
 with (ROOT/'predictions.csv').open('w') as h:
  w=csv.DictWriter(h,fieldnames=preds[0].keys()); w.writeheader(); w.writerows(preds)
 for name in sorted({r['model'] for r in rows}):
  print(name,[(s,round(np.mean([r['macro_f1'] for r in rows if r['model']==name and r['stress']==s]),4)) for s in [False,True]])
if __name__=='__main__': main()
