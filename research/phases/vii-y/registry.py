"""Rebuild the registry or validate a published snapshot without fetching audio."""
import argparse
from collections import Counter, defaultdict
import csv
import json
from pathlib import Path
import re

from sources import wav_rows, fstf, ottawa, ahu, mafa, mcad, check, HERE, digest
from acquire import DATA

FIELDS = ('source path sha256 hz samples microphone lab rig machine specimen session '
          'rpm load load_unit state element mechanism position detail lineage verification '
          'partition target3').split()
SIZE = dict(FSTF=36, Ottawa=60, AHU=60, MAFAULDA=48, MCAD=225, DCASE=320, ESC10=100)
ROLE = dict(FSTF='fit',Ottawa='fit',AHU='validation',MCAD='transfer',
            DCASE='anomaly_only',ESC10='background_only',MAFAULDA='position_audit')
Y = {'normal','inner','outer'}


def assign(r):
    s = r['source']
    target = ''
    if s in ('FSTF','Ottawa','AHU','MCAD') and r['verification']=='decoded':
        if r['state']=='normal':
            target = 'normal'
        elif r['element'] in ('inner','outer'):
            target = r['element']
    return ROLE[s], target


def validate(rows):
    check(Counter(r['source'] for r in rows)==SIZE,'Unexpected source counts')
    check(len({(r['source'],r['path']) for r in rows})==len(rows),'Repeated recording')
    seen = set()
    groups = {}
    runs = defaultdict(set)
    pairs = defaultdict(set)
    for r in rows:
        s = r['source']
        h = r['sha256']
        check(re.fullmatch('[0-9a-f]{64}',h) and h not in seen,'Missing or duplicate digest')
        seen.add(h)
        check(int(r['hz'])>0 and int(r['samples'])>0,'Invalid signal')
        for field in ('lab','rig','machine','specimen','session'):
            key = (field,r[field])
            if r[field]:
                check(groups.setdefault(key,r['partition'])==r['partition'],'Partition leak: '+field)
        check((r['partition'],r['target3'])==assign(r),'Changed assignment')
        status = 'decoded'
        if s=='MCAD':
            group,seg,_ = r['path'].split('.')
            check(r['session']=='MCAD:'+group and r['detail']=='segment'+seg,'Invalid run')
            runs[group].add(seg)
            if seg!='1':
                status = 'catalog_only'
        if s=='AHU':
            check(r['session'] and (r['specimen'] or r['detail']=='healthy_ref'),'Missing AHU group')
            pairs[r['session']].add(r['microphone'])
        if s=='MAFAULDA' and r['detail']=='cage_fault':
            check(not r['element'] and not r['target3'],'Disputed label')
        if s=='Ottawa':
            check(r['specimen']=='Ottawa:'+r['path'].split('_')[1],'Specimen ID')
            check(float(r['load'])==(0 if r['element']=='ball' else 400),'Unexpected load')
        check(r['verification']==status,'Unverified data')
    check(len(pairs)==30 and all(v=={'DM','PM'} for v in pairs.values()),'Broken channels')
    check(len(runs)==45 and all(v==set('12345') for v in runs.values()),'Broken MCAD grid')
    for role,counts in [('fit',[26,16,16]),('validation',[6,18,18]),('transfer',[9,9,9])]:
        counted = Counter(r['target3'] for r in rows if r['partition']==role and r['target3'])
        check(counted==dict(zip(['normal','inner','outer'],counts)),role+' labels')


def reserve(data):
    check(data['doi']['id']=='10.17632/yc8yhg5xjd.2','IM-VACD version')
    return sorted([dict(id=r['id'],folder=r['folder_id'],filename=r['filename'],
                        sha256=r['content_details']['sha256_hash'],size=r['content_details']['size'])
                   for r in data['files']],key=lambda r:r['id'])


def summarize(rows,channels,locked):
    validate(rows)
    names = {r['path'] for r in rows if r['source']=='MCAD' and r['verification']=='decoded'}
    check(len(channels)==135 and {(r['file'],int(r['signal']),r['unit']) for r in channels}
          =={(n,i,u) for n in names for i,u in [(1,'V'),(2,'Pa'),(3,'Pa')]},'Missing channels')
    check(len({r['sha256_float32_le'] for r in channels})==135,'Duplicate channel')
    check(len(locked)==len({r['sha256'] for r in locked})==len({r['id'] for r in locked})==256,
          'Reserve mismatch')
    check({r['sha256'] for r in locked}.isdisjoint(r['sha256'] for r in rows),'Reserve overlap')
    out = {}
    for s in SIZE:
        part = [r for r in rows if r['source']==s]
        out[s] = dict(files=len(part),decoded=sum(r['verification']=='decoded' for r in part),
                      partition=ROLE[s],target3=dict(Counter(r['target3'] for r in part if r['target3'])))
    return dict(registry=len(rows),decoded=sum(r['verification']=='decoded' for r in rows),
                sources=out, matched_files=sum(bool(r['target3']) for r in rows),
                reserved_metadata=len(locked),reserved_audio_opened=0,
                confirmed_blind_bearing_rigs=0)


def write(path,rows):
    with path.open('w',newline='',encoding='utf8') as fp:
        w = csv.DictWriter(fp,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)


def load(path):
    with path.open(newline='',encoding='utf8') as f:
        return list(csv.DictReader(f))


def build(cache,out):
    rows,channels = [],[]
    for gen in [wav_rows(cache),fstf(cache),ottawa(cache),ahu(cache),mafa(cache),mcad(cache,channels)]:
        for r in gen:
            r['partition'],r['target3'] = assign(r)
            rows.append({k:str(r.get(k,'')) for k in FIELDS})
    rows.sort(key=lambda r:(r['source'],r['path']))
    locked = reserve(json.loads((cache/'im.json').read_text()))
    report = summarize(rows,channels,locked)
    out.mkdir(parents=True,exist_ok=True)
    write(out/'registry.csv',rows)
    write(out/'channels.csv',channels)
    write(out/'reserve.csv',locked)
    (out/'summary.json').write_text(json.dumps(report,indent=2,sort_keys=True)+'\n')
    files = ['registry.csv','channels.csv','reserve.csv','summary.json']
    (out/'SHA256SUMS').write_text(''.join(digest(out/f)+'  '+f+'\n' for f in files))
    return report


def verify(out):
    for line in (out/'SHA256SUMS').read_text().splitlines():
        h,name = line.split()
        check(digest(out/name)==h, name+' differs')
    stats = summarize(*(load(out/(k+'.csv')) for k in ('registry','channels','reserve')))
    check(stats==json.loads((out/'summary.json').read_text()),'Summary mismatch')
    return stats


if __name__=='__main__':
    ap = argparse.ArgumentParser(description=__doc__)
    ap.add_argument('--cache',type=Path)
    ap.add_argument('--out',type=Path,default=HERE/'snapshot')
    args = ap.parse_args()
    if args.cache:
        if args.out.resolve()==(HERE/'snapshot').resolve():
            ap.error('Use a separate --out directory for rebuilds')
        build(args.cache,args.out)
    print(json.dumps(verify(args.out),indent=2))
