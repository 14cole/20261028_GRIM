"""Independent of the solver. Check field parity, paired timings and probe coverage."""
import hashlib
import json
import math
from pathlib import Path
from statistics import median

HERE = Path(__file__).resolve().parent
FIRST = HERE.parent / "raw"
FRESH = HERE / "records"

def read(folder, name):
    return json.loads((folder / (name + ".json")).read_bytes())

def fmt(series, factor=1):
    s = [v * factor for v in series]
    return f"{median(s):.3f} ({min(s):.3f} to {max(s):.3f})"

def timings():
    first = read(FIRST, "paired-4t")
    single = read(FIRST, "single-4t")
    a = [single] + [read(FRESH, f"single{i}") for i in [2,3]]
    b = [first] + [read(FRESH, f"paired{i}") for i in [2,3]]
    for x,y in zip(a,b):
        for actual,expected in [(x,single),(y,first)]:
            assert actual['backend'] == 'cpu_hmatrix' and actual['gate']
            assert actual['fields']==expected['fields']
            assert actual['condition']<=1e6
        assert x['retry']['cluster']==140 and x['retry']['row']==10051
        assert x['events']==single['events'] and y['operators']==first['operators']
        assert y['comparisons']==first['comparisons'] and y['threads']==4
        assert y['comparisons']['air-repair']['hash']==x['fields']
        event, = y['events']
        assert event['node']==140 and event['bytes']==12215120
        assert event['trigger']==event['restored']
        for k in ('trigger','calibration','1751','8147','restored'):
            assert max(max(w) for w in event[k].values())<=1.e-11
        print("HH and both", x['time'],y['seconds'],x['rss'],y['peak'])
    for k,m in [('wall',[(v['time'],w['seconds']) for v,w in zip(a,b)]),
                ('RSS',[(v['rss'],w['peak']) for v,w in zip(a,b)]),
                ('hook',[(v['retry']['total'],w['events'][0]['elapsed']) for v,w in zip(a,b)])]:
        print(k,fmt([v for v,w in m]), fmt([w for v,w in m]), 'paired percent',fmt([w/v-1 for v,w in m],100))
    for k in ('compressed_assembly','factorization','condition_estimation'):
        print(k,fmt([v['stages'][k] for v in b]))

def probe():
    cases = ['offset','magnetic','lossy','oval','petal','air']
    for name in cases:
        p = read(FRESH,'probe-'+name)
        ids = p['rows']
        assert p['case']==name and p['extra']==p['n']*8
        assert len(set(ids))==len(ids)==8 and ids==sorted(ids)
        assert not set(ids).intersection(p['holdout']+p['calibrated'])
        a,b = p['leaf']
        assert a<=p['worst_position']<b and a<=ids[0]<=ids[-1]<b
        assert p['worst_position'] in p['calibrated']
        for q in ['TE','TM']:
            assert len(p['errors'][q])==8
            assert all(math.isfinite(x) and x>=0 for pair in p['errors'][q] for x in pair)
        high = max(v for q in p['errors'].values() for pair in q for v in pair)
        assert (high>1e-11)==p['trigger']
        print(name,p['n'],p['top'],high,p['trigger'],p['extra'],p['rank_seconds'],p['probe_seconds'])
        if name=='air':
            ev = read(FIRST,'paired-census')['events'][0]
            bad = {k:set(x['before']['positions']) for k,x in ev['audit']['channels'].items()}
            for k in bad:
                got = {pos for pos,scores in zip(ids,p['errors'][k]) if max(scores)>1e-11}
                assert got==bad[k].intersection(ids)
                print(k, 'misses hit',len(got))
            left = sorted(set(range(a,b))-set(p['calibrated']+p['holdout']))
            common, extra = divmod(len(left),8)
            start = 0
            probs = []
            for j in range(8):
                size = common+int(j<extra)
                segment = set(left[start:start+size])
                assert ids[j] in segment
                probs.append(len(segment.intersection(bad['TM']|bad['TE']))/size)
                start += size
            # Conditional on a fixed assembly and the two *passing* samples.
            assert not (bad['TM']|bad['TE']).intersection(p['calibrated']+p['holdout'])
            fresh=p['n']-len(set(p['calibrated']+p['holdout']))
            remaining=len(bad['TM']|bad['TE'])
            pool_hit=1-math.comb(fresh-remaining,8)/math.comb(fresh,8)
            print('Conditional coverage for this control',1-math.prod(1-x for x in probs), probs)
            print('Uniform eight-row control',pool_hit, 'from',fresh,'fresh positions')

if __name__=='__main__':
    if not __debug__:raise RuntimeError('Enable assertions')
    sums=HERE/'SHA256SUMS.txt'
    if sums.exists():
        for line in sums.read_text().splitlines():
            sha,name=line.split('  ',1)
            assert hashlib.sha256((HERE/name).read_bytes()).hexdigest()==sha
    timings()
    probe()
    print('Verified')
