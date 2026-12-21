"""Offline verification of recorded measurements. Uses only the standard library."""
import json,hashlib,math,statistics
from pathlib import Path
from collections import Counter
root=Path(__file__).resolve().parent
raw=root/'raw'
ext=root/'extension'
def read(f):
    return json.loads(f.read_bytes())
def check(d):
    assert [x['columns'] for x in d['checks']]==[256,105,256,105]
    assert d['gates'] and d['condition']<=1e6
    assert (d['over']==0)==(max(d['field'])<=1e-10)
    for b in d['checks']:
        for k in ['total'] if d['backend']=='cpu' else ['total','solve','operator']:
            for j in (0,1):
                assert math.isfinite(b[k][j]) and 0<=b[k][j+2]<=b['columns']
                assert (b[k][j]<=1.e-12)==(b[k][j+2]==0)

def stats(records):
    print('systems',len(records),'max field',max(max(d['field']) for d in records),
       'field misses',sum(d['over'] for d in records),'db',max(d['db'] for d in records),
       'phase',max(d['phase'] for d in records),'deep',sum(d['low'] for d in records))
    for key in ['total','solve','operator']:
        vals=[b[key] for d in records for b in d['checks'] if key in b]
        if vals:
            print(key, [max(x[k] for x in vals) for k in (0,1)], [sum(x[k] for x in vals) for k in (2,3)])
    print('clean',sum(d['over']==0 and all(max(b['total'][:2])<=1.e-12 for b in d['checks']) for d in records))

def scores():
    old=read(raw/'placements.json')
    results=read(ext/'placements.json')
    assert len(old)==21 and len(results)==29
    assert not set(old).difference(results)
    for first in [True,False]:
        labels=sorted(k for k in results if (k in old)==first)
        stock=[]
        dense=[]
        for k in labels:
            a=read(raw/(k+'-list.json'))
            f=read(ext/'projections'/(k+'.json'))
            assert not f['nominated'] and f['projected']<=1e-11
            assert f['screen_entries']==8*a['n'] and len(f['columns'])==8
            assert len(set(a['extra']))==8 and not set(a['extra']).intersection(a['hold']+a['cal'])
            for pol,t in a['channels'].items():
                assert not t['bad'] and max(t['maxima'])<=1e-11
                assert set(f['flag'][pol])==set(t['blocks'])
                assert all(len(v[3])==v[1]-v[0] for v in t['blocks'].values())
            x=read(raw/(k+'-stock.json'))
            y=read(raw/(k+'-dense.json'))
            assert x['n']*x['degree']*4==a['n'] and x['backend']=='cpu_hmatrix' and y['backend']=='cpu'
            check(x)
            check(y)
            stock.append(x)
            dense.append(y)
        print('First panel' if first else 'Additional panel')
        stats(stock)
        print('Dense')
        stats(dense)
        for arm in ['one','eight','wide','two_eight']:
            sums=Counter()
            for k in labels:
                r=Counter(results[k][arm])
                if first:assert {v:n for v,n in r.items() if v!='columns'}==old[k][arm]
                assert sum(r[j] for j in ['unavailable','no_violation','calibration','holdout','escaped'])==1024
                assert 0<=r['columns']<=r['escaped'] and r['probe']<=r['escaped']-r['outside']
                sums.update(r)
            print(arm,dict(sums))

def runs():
    out=[]
    for f in sorted([*raw.glob('*-ok.json'),*(ext/'solves').glob('*.json')]):
        d=read(f)
        check(d)
        if d['backend']=='cpu':continue
        if d['weights']:
            ev,=d['weights']
            if ev.get('committed'):
                assert d['backend']=='cpu_hmatrix' and ev['original_intact'] and ev['triggered']
                assert ev['entries']<=524288 and ev['bytes']>=ev['payload'] and ev['trigger']==ev['restored']
                for key in ['calibration','trigger','1751','8147','restored']:
                    assert max(max(x) for x in ev[key].values())<=1.e-11
                assert ev['audit']['rows']==d['n']*d['degree']*4
                for z in ev['audit']['channels'].values():
                    assert z['before']['misses']>0
                    assert not z['after']['misses'] and max(z['after']['maxima'])<=1e-11
                out.append(d)
            if d['case'].endswith('-none-ok'):
                assert d['digest']==read(raw/(d['case'].split('-')[0]+'-stock.json'))['digest']
    print('committed paired repairs including repeats')
    stats(out)
    for label,stop in dict(cap='HMatrixRejected',crc='OperatorIntegrityError',cancel='InterruptedError',
                           storage='MemoryError',probe='HMatrixRejected',two='HMatrixRejected').items():
        key='conflict' if label=='two' else 'local'
        r,=read(raw/f'mild0-repair-{key}-{label}.json')
        assert r['denied']==stop and r['original_intact'] and not r.get('committed')
    for case in ['lobes0','sister0']:
        needle=read(ext/'solves'/f'{case}-columns-needle.json')
        assert not needle['weights'][0]['triggered'] and needle['over']>0
        away=read(raw/f'{case}-repair-away-ok.json')
        assert away['over']>0 and not away['weights'][0]['triggered']
        col=read(ext/'solves'/f'{case}-columns-away.json')
        assert col['weights'][0]['committed']
    ladder=[read(raw/f'ring{n}-repair-local-ok.json')['series']['error'] for n in (288,416,576)]
    assert all(ladder[0][i]>ladder[1][i]>ladder[2][i] for i in (0,1))
    print('cylinder series',ladder)

def historical():
    before,after=[read(ext/f'air-{a}.json') for a in ['columns','rows']]
    assert before['n']==after['n']==22794 and before['gate'] and after['gate']
    assert before['events'][0]['triggered'] is False and before['comparisons']['air-control']['field']==[0.,0.]
    assert before['digest']=='0111c5125fe18e76d50977a9bf909878936933eabfa2d97aea4e92c94b74305d'
    ev,=after['events']
    assert ev['committed'] and not ev['initial_rejected'] and ev['node']==140 and ev['original_intact']
    assert ev['trigger']==ev['restored'] and ev['bytes']==12215120
    assert min(ev['scores'])>1e-11 and after['comparisons']['air-repair']['field'][1]==0
    assert after['digest']=='34fa1a748dd8aef4722c295d0144b62c6b53a59fbc5d29b3b360adb3e6bd9663'
    for case in ['lobes0','skew0','sister0','skew2','lens0','test22','test24']:
        path=raw/f'{case}-repair-away-ok.json'
        a=read(path if path.exists() else ext/'solves'/f'{case}-repair-away.json')
        assert a['over']==722 and a['gates'] and not a['weights'][0]['triggered']
        if case!='skew0':
            b=read(ext/'solves'/f'{case}-columns-away.json')
            assert b['weights'][0]['committed'] and max(b['field'])<max(a['field'])
    for file in [*raw.glob('*-hidden-ok.json'),*raw.glob('*-conflict-ok.json'),*(ext/'solves').glob('*-hidden.json')]:
        z=read(file)
        assert z['over']==0 and z['backend']=='cpu_compressed'
        assert z['weights'][0]['original_intact'] and not z['weights'][0].get('committed')
    print('Historical, displaced and compound cases checked')

def times():
    recs=sorted((root/'timed').glob('*.json'))
    assert len(recs)==48
    median=statistics.median
    for case in ['lobes0','sister0']:
        for arm in ['stock-none','repair-none','columns-none','fallback-local','repair-local','columns-local','stock-stockhit','repair-stockhit']:
            group=[read(root/'timed'/f'{case}-{arm}-{i}.json') for i in range(3)]
            ref=raw/f'{case}-{arm}-ok.json'
            if arm=='stock-none':ref=raw/f'{case}-stock.json'
            if not ref.exists():ref=ext/'solves'/f'{case}-{arm}.json'
            a=read(ref)
            assert all(d['digest']==a['digest'] and d['gates'] and d['backend']==a['backend'] for d in group)
            print(case,arm,' '.join(f'{median(x):.3f} [{min(x):.3f}, {max(x):.3f}]'for x in [[d[k]for d in group]for k in ['wall','rss']]),
                *[round(median([d['stages'][k]for d in group]),3)for k in ['compressed_assembly','factorization']],
                a['requests'],round(a['retained'],2),a['ranks'],a['inverse'],sum(d['same']for d in group))

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Assertions required')
    if (root/'SHA256SUMS.txt').exists():
        for line in (root/'SHA256SUMS.txt').read_text().splitlines():
            digest,file=line.split('  ',1)
            assert hashlib.sha256((root/file).read_bytes()).hexdigest()==digest
    scores()
    runs()
    historical()
    times()
    print('Verified')
