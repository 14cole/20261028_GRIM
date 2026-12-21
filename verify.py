"""Offline verification of the compact records. Optional private field replay."""
from collections import Counter
import hashlib
import json
import math
from pathlib import Path
from statistics import median
import sys

HERE = Path(__file__).resolve().parent
TAG = '8aca97352af264261fc95424ddff4399315028d62e214e58afbbb0edc7aa71fb'


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def read(n):
    return json.loads((HERE/n).read_bytes())


def checksum(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def main(raw=None):
    if (HERE/'SHA256SUMS').is_file():
        for line in (HERE/'SHA256SUMS').read_text().splitlines():
            h, name = line.split('  ')
            check(name == Path(name).name and checksum(HERE/name) == h, 'file mismatch '+name)
    rows = [json.loads(line) for name in ('runs.jsonl','controls.jsonl')
            for line in (HERE/name).read_text().splitlines()]
    check([r['id'] for r in rows] == list(range(1,41)), 'missing run')
    mix = Counter((m,w) for w in ('auto','two') for m in ('off','on','slow','on','off'))
    for name in ('main','pr','fix','combo'):
        cases = [r for r in rows if r['tree']==name]
        check(Counter((r['listener'],r['requested']) for r in cases)==mix, 'unbalanced')
        for r in cases:
            check(r['digest']==TAG and r['count']==3610 and r['before_close']==5 and not r['failed'],
                  'field mismatch or incomplete')
            check(r['active']==2 and r['units']==[[1554,2]]+[[1550,2]]*4 and
                  0<r['tree_reservation']<=3.2 and r['wall']>r['inner']>=r['close']>0, 'plan or time')
            ui = r['listener']!='off'
            check((r['last']==5000 and r['events']>0) if ui else
                  (r['last'] is None and r['events']==0), 'listener')
            check(r['stalled']==(r['rescued']>0) and r['stalled']==(r['close']>=8), 'rescue')
            if name in ('main','pr'):
                check(r['transport']=='queue' and r['capacity']==8192, 'pipe')
            else:
                check(r['transport']==('counters' if ui else 'none') and not r['stalled'], 'transport')
            if raw:
                p=raw/('raw/t%02d.bin'%r['id'])
                check(checksum(p)==TAG and p.stat().st_size==3610*16, 'raw field')
        print(name, 'rescued IDs', [r['id'] for r in cases if r['stalled']],
              'median inner/wall/close, max close, median parent/largest-child MiB',
              *[round(median(r[k] for r in cases),4) for k in ['inner','wall','close']],
              round(max(r['close'] for r in cases),4),
              *[round(median(r[k] for r in cases)/1024,2) for k in ['parent_kib','largest_child_kib']])
    d=read('audit.json')
    check(d['field_hash']==TAG and d['job']['pair']==0, 'wrong audit')
    check(d['run']['geometry']==d['reference']['geometry'] and d['run']['native']==d['reference']['native']
          and [(u['n'],u['mesh']) for u in d['run']['units']]==
          [(u['n'],u['mesh']) for u in d['reference']['units']], 'audit inputs')
    counts = {str(i)+'-'+pol:0 for i in range(5) for pol in ('TE','TM')}
    for c in d['checks']:
        check(c['first']==counts[c['channel']] and c['columns']>0, 'missing batch')
        counts[c['channel']]+=c['columns']
        check(0<=c['physical']<=1e-12 and 0<=c['equilibrated']<=1e-12, 'residual')
    check(set(counts.values())=={361}, 'incomplete audit')
    e=d['validation']['errors']
    check(e['columns']==3610 and max(e['vv'],e['hh'])==e['field']<=1e-10, 'field error')
    for name in ['rehearsal.json','recheck.json']:
        m=read(name)
        check(m['field_digest']==TAG and m['count']==3610 and m['platform']=='linux', 'rehearsal')
    if raw:
        stage=raw/'dense-standalone/stage'
        check(checksum(stage/'fields.bin')==TAG and checksum(stage/'reference.bin')==d['reference_hash'],
              'raw audit')
        import numpy as np
        def fields(path):
            return np.fromfile(path,dtype='<c16').reshape(5,361,2)
        ref=fields(stage/'reference.bin')
        ratio=np.max(abs(fields(stage/'fields.bin')-ref),axis=1)/np.max(abs(ref),axis=1)
        for i,k in enumerate(('vv','hh')):
            check(math.isclose(float(ratio[:,i].max()),e[k],rel_tol=1e-10), 'raw '+k)
    print('40 returns, 144400 values, 3610 audited columns. Digest',TAG)


if __name__=='__main__':
    main(Path(sys.argv[1]) if len(sys.argv)>1 else None)
