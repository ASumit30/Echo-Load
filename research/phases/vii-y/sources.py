"""Single-file metadata from verified sources. No waveform leaves the local cache."""
import csv
import hashlib
from io import BytesIO, StringIO
import json
from pathlib import Path
import re
import zipfile

import numpy as np
from scipy.io import loadmat, wavfile

from acquire import DATA, HERE, catalog, digest
from decode import decode
from mafa import manifest


def check(ok, what):
    if not ok:
        raise ValueError(what)


def sha(b):
    return hashlib.sha256(b).hexdigest()


def row(source, name, hash_, rate, n, mic, state, **kwargs):
    return dict(source=source, path=name, sha256=hash_, hz=rate, samples=n, microphone=mic,
                state=state, verification='decoded', **kwargs)


def wav_rows(cache):
    corpus = cache/'Echo-Load-Phase-3-WAV-Corpus.zip'
    audit = HERE.parents[1]/'archives/Echo-Load-Phase-VII-K.zip'
    check(digest(audit)=='13204215005836fd1ad6dad4f8576b89bee09017d4e59094bf5a1a41825ffc2a','audit')
    with zipfile.ZipFile(audit) as z:
        k = {}
        for part in ['dcase','full']:
            inv = list(csv.DictReader(StringIO(z.read('phase-vii-k/frozen/'+part+'/inventory.csv').decode())))
            files = {r['path']:r['sha'] for r in inv}
            check(len(files)==256 and (not k or k==files),'audit window mismatch')
            k = files
    with zipfile.ZipFile(corpus) as z:
        manifest_ = json.loads(z.read('acquisition.json'))+json.loads(z.read('other-machine-acquisition.json'))
        check(len(manifest_)==420,'Phase 3 count')
        for r in manifest_:
            name = r['path']
            raw = z.read('raw/'+name)
            h = sha(raw)
            check(h==r['sha256'],name)
            fs,x = wavfile.read(BytesIO(raw))
            check(x.ndim==1 and np.ptp(x.astype(float))>0 and np.isfinite(x).all(), name)
            if name.startswith('esc10/'):
                yield row('ESC10',name,h,fs,len(x),'unknown','background',lab='field',
                          session='ESC10:'+r['source_group'], detail=r['label'], lineage='III')
            else:
                check(r['label'] in ('normal','anomaly'),name)
                if r['family'] in ('fan','pump'):
                    check(k.pop(name)==h,name)
                yield row('DCASE',name,h,fs,len(x),'mono',r['label'],machine='DCASE:'+r['group'],
                          detail=r['family'],lineage='III+K' if r['family'] in ('fan','pump') else 'III')
        check(not k,'Missing K files')


def fstf(cache):
    path = cache/'fstf.zip'
    check(digest(path)=='6881d7eaefb3af0b17b6d54996a4221631326c2d019d712893fc0245b490ed0d','FSTF')
    with zipfile.ZipFile(path) as z:
        for name in z.namelist():
            if not name.endswith('.mat'):
                continue
            c = int(re.search(r'Case ([1-6])',name)[1])
            rpm = int(re.search(r'(\d{3,4}) *rpm',name)[1])
            mic = 'stethoscope' if 'Datasets 1-' in name else 'direct'
            raw = z.read(name)
            x = loadmat(BytesIO(raw),squeeze_me=True)['x']
            check(x.ndim==1 and np.isfinite(x).all() and np.ptp(x)>0,name)
            element = ('inner','outer','ball','','','inner+outer+ball')[c-1]
            yield row('FSTF',name,sha(raw),44100,len(x),mic,'normal' if c==4 else 'fault',
                      lab='FSTF',rig='FSTF:rotor',rpm=rpm,element=element,detail='case'+str(c),
                      mechanism='looseness' if c==5 else '', lineage='P')


def ottawa(cache):
    m = json.loads((cache/'ott.json').read_text())
    check(m['doi']['id']=='10.17632/y2px5tg92h.5','Ottawa DOI')
    expected = {r['filename']:r['content_details']['sha256_hash'] for r in m['files']
                if r['filename'].endswith('.mat')}
    with zipfile.ZipFile(cache/'ott.zip') as z:
        for path in z.namelist():
            if not path.endswith('.mat'):
                continue
            name = Path(path).name
            prefix,bearing,stage = Path(name).stem.split('_')
            check(1<=int(bearing)<=20 and stage in ('0','1','2'),name)
            check(prefix==('H' if stage=='0' else 'IOBC'[(int(bearing)-1)//5]), name)
            raw = z.read(path)
            h = sha(raw)
            check(h==expected.pop(name),name)
            x = loadmat(BytesIO(raw),squeeze_me=True)[name[:-4]]
            check(x.shape==(420000,5) and np.isfinite(x[:,1]).all() and np.ptp(x[:,1])>0,name)
            check(not np.any(x[1:,2:4]) and x[0,2]>0, 'Speed or load layout '+name)
            elem = {'I':'inner','O':'outer','B':'ball','C':'cage','H':''}[prefix]
            yield row('Ottawa',name,h,42000,len(x),'column2','normal' if prefix=='H' else 'fault',
                      lab='Ottawa',rig='Ottawa:UORED',specimen='Ottawa:'+bearing,element=elem,
                      rpm=float(x[0,2]),load=float(x[0,3]),load_unit='N',detail='stage'+stage,lineage='Q')
    check(not expected,'Missing Ottawa files')


def ahu(cache):
    manifest_ = json.loads((HERE.parent/'vii-w-online/results_measured.json').read_text())['ahu']
    for mode in ('dm','pm'):
        for r in manifest_['manifest_'+mode]:
            name = r['filename']
            raw = (cache/name).read_bytes()
            check(sha(raw)==r['sha256'],name)
            m = loadmat(BytesIO(raw),squeeze_me=True)
            x = m['Datas']
            check(m['fs']==20000 and x.shape==(500000,) and np.isfinite(x).all() and np.ptp(x)>0,name)
            healthy = r['label']=='healthy'
            group = 'AHU:'+r['specimen']
            yield row('AHU',r['source_path'],r['sha256'],20000,len(x),mode.upper(),
                      'normal' if healthy else 'fault',lab='AHU',rig='AHU:mirror',
                      specimen='' if healthy else group,session=group+':'+str(r['rpm']),
                      detail='healthy_ref' if healthy else '',rpm=r['rpm'],load=5,load_unit='kN',
                      element='' if healthy else r['label'],mechanism='' if healthy else r['mechanism'],
                      lineage='W-online')


def mafa(cache):
    for name,(h,origin) in manifest().items():
        raw = (cache/name).read_bytes()
        check(sha(raw)==h,name)
        x = np.loadtxt(BytesIO(raw),delimiter=',')
        check(x.shape==(250000,8) and np.isfinite(x[:,7]).all() and np.ptp(x[:,7])>0,name)
        pos = name.split('/')[0]
        normal = pos=='normal'
        family = '' if normal else name.split('/')[1]
        elem = {'ball_fault':'ball','outer_race':'outer','cage_fault':'','':''}[family]
        yield row('MAFAULDA',name,h,50000,len(x),'column8','normal' if normal else 'fault',
                  lab='UFRJ',rig='UFRJ:MFS',rpm=round(float(Path(name).stem)*60,5),
                  element=elem,position='' if normal else pos,detail=family,
                  load='' if normal else 0,load_unit='' if normal else 'g_added_imbalance',
                  lineage=origin)


def mcad(cache,channels):
    for key in DATA:
        for r in catalog(cache/'mcad',key):
            name = r['filename']
            if r['chunk']==1:
                signals = decode(cache/'mcad'/name,r)
                for item in signals:
                    channels.append(dict(file=name,**item))
            state = 'normal' if r['element']=='healthy' else 'fault'
            data = row('MCAD',name,r['sha256'],32768,19660800,'1V+2Pa+3Pa',state,
                       lab='GUET',rig='GUET:MCAD',session='MCAD:'+name.split('.')[0],
                       rpm=r['rpm'],load=r['load'],load_unit='percent_rated_torque',
                       element='' if state=='normal' else r['element'],
                       mechanism='' if state=='normal' else r['mechanism'],
                       detail='segment'+str(r['chunk']),lineage=key+'.1')
            if r['chunk']!=1:
                data['verification']='catalog_only'
            yield data
