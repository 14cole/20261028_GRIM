"""Offline numeric consistency checks on the published tables. No package installs or network."""
import csv
import hashlib
import math
from collections import Counter
from pathlib import Path
from statistics import median

ROOT = Path(__file__).resolve().parent
if not __debug__:
    raise RuntimeError("Enable assertions")


def inventory():
    want = {}
    for s in (ROOT/'SHA256SUMS').read_text().splitlines():
        digest, name = s.split('  ', 1)
        f = (ROOT / name).resolve()
        assert f.is_relative_to(ROOT) and f not in want
        want[f] = digest
    actual = {f for f in ROOT.rglob('*') if f.is_file() and f.name != 'SHA256SUMS'
              and '__pycache__' not in f.parts}
    assert set(want) == actual
    for f, h in want.items():
        assert hashlib.sha256(f.read_bytes()).hexdigest() == h, f.name
    print(len(want), 'files checked')


def table(stem):
    with (ROOT/'results'/(stem+'.csv')).open(newline='') as h:
        data = list(csv.DictReader(h))
    assert data
    for r in data:
        for k in r:
            assert r[k].lower() not in {'nan', 'inf', '-inf'}, (stem, k, r[k])
    return data


def same(x, y):
    assert math.isclose(float(x), float(y), rel_tol=1e-10, abs_tol=1e-14), (x,y)


def hits(rows, keys):
    return [sum(int(r[k]) for r in rows) for k in keys]


def audit():
    data = table('audits')
    controls = {}
    arms = ['stock','shared']
    for r in data:
        key = r['group'], r['case'], r['arm']
        assert key not in controls
        controls[key] = r
        for metric in ['phys','eq','field']:
            value = float(r['peak' if metric=='field' else metric])
            misses = int(r[metric+'_misses'])
            assert 0 <= misses <= 722 and (misses > 0) == (value > (1e-10 if metric=='field' else 1e-12))
        same(r['peak'], max(float(r['vv']),float(r['hh'])))
    assert Counter(r['group'] for r in data)=={'audit':68,'controls':12,'mixed':4,'tiled':2,'projection':2}
    for (label,k,a), r in controls.items():
        for s in arms:
            b=controls[label,k,s]
            assert all(r[m]==b[m] for m in ('scene','mesh','reference','n'))
    for group in sorted({r['group'] for r in data}):
        for a in arms:
            part = [r for r in data if r['group']==group and r['arm']==a]
            fail = hits(part,['phys_misses','eq_misses','field_misses'])
            if group=='audit':
                assert len(part)==34 and fail==([0,4490,1391] if a=='stock' else [0,0,0])
            print(group,a,len(part)*722,'physical, equilibrated, field',fail)
    series = table('series')
    assert len(series)==9
    for a in arms+['dense']:
        s = [r for r in series if r['arm']==a]
        assert [r['case'] for r in s]==['cyl192','cyl384','cyl768']
        for k in ['vv','hh']:
            for x,y in zip(s,s[1:]):
                assert 3.8 < float(x[k])/float(y[k]) < 4.2
    return controls


def timing(controls):
    clocks = table('clocks')
    pairs = table('pairs')
    cases = table('cases')
    key = lambda r:(r['group'],r['case'],r['ghz'],r['rep'])
    index = {(key(r),r['arm']):r for r in clocks}
    assert len(index)==len(clocks)==2*len(pairs)
    assert Counter(p['group'] for p in pairs)=={'compressed':60, 'automatic':48, 'range':30, 'scaling':24}
    assert len(set(map(key,pairs)))==len(pairs)
    for p in pairs:
        a,b=[index[key(p),arm] for arm in ('stock','shared')]
        assert all(a[k]==b[k] for k in ['mesh','scene','n','budget','policy','threads'])
        if p['group']=='compressed':
            for x in (a,b):
                assert x['fields']==controls['audit',x['case'],x['arm']]['fields']
        for k in ['wall','cpu','solve','assembly','factor','rss','operator_MiB','coefficients']:
            if float(a[k]):
                same(p[k],100*(float(b[k])/float(a[k])-1))
            else:
                assert not p[k]
    assert len(cases)==36
    for c in cases:
        raw=[p for p in pairs if p['case']==c['case'] and p['group']==c['group']]
        assert sorted(r['rep'] for r in raw)==['0','1','2']
        for k in ('wall','rss','assembly','factor'):
            same(c[k],median(float(t[k]) for t in raw))
        assert int(c['wins'])==sum(float(t['wall'])<0 for t in raw)
    for row in table('sensitivity'):
        group=row['group']
        if row['selection']!='all':continue
        primary=[c for c in cases if c['group']==group and c['family']!='stress']
        fams={c['family'] for c in primary}
        assert len(fams)==8 and len(primary)==16
        for k in ('wall','rss','assembly','factor'):
            same(row[k],median(median(float(c[k]) for c in primary if c['family']==f) for f in fams))
        print(group,'balanced wall and peak RSS',*(round(float(row[k]),2) for k in ('wall','rss')))
    assert len(table('sweeps'))==6
    refusals = table('admission') if (ROOT/'results/admission.csv').exists() else []
    for r in refusals:
        assert int(r['exit'])!=0 and r['reason'].startswith('MemoryError:')
    for s in table('sweeps'):
        fails=[t for t in refusals if t['case']==s['case'] and t['arm']==s['arm']]
        same(len(fails),s['admission_misses'])
        same(sum(float(t['wall']) for t in fails),s['failed_wall'])
        r=[t for t in clocks if t['group']=='range' and t['case']==s['case'] and t['arm']==s['arm']]
        assert sorted(float(t['ghz']) for t in r)==list(range(1,11))
        same(s['peak'],max(float(t['rss']) for t in r))
        for k in ('wall','cpu','solve','assembly','factor','estimate','pack'):
            same(s[k],sum(float(t[k]) for t in r))
        print(s['case'],s['arm'],'ten frequencies',round(float(s['wall']),2),'s')
    refs=table('vs_dense')
    assert len(refs)==2*(60+48+24+11)
    assert len({(key(r),r['arm']) for r in refs})==len(refs)
    for r in refs:
        assert (key(r),r['arm']) in index
        assert (float(r['peak'])>1e-10)==(int(r['field_misses'])>0)
    assert len(table('requests'))==12
    for r in table('requests'):
        assert r['mesh'] and r['peak'] and float(r['total_wall'])>=float(r['total_solve'])
    for r in table('scaling'):
        rows=[p for p in pairs if p['group']=='scaling' and p['case']==r['case']]
        for k in ('wall','rss'):
            same(r[k],median(float(p[k]) for p in rows))
        assert int(r['faster'])==sum(float(t['wall'])<0 for t in rows)
    assert len(table('references'))==5 and len(table('scaling'))==8
    ep=table('endpoints')
    assert len(ep)==4
    for r in ep:
        c=next(x for x in clocks if x['group']=='range' and x['case']==r['case']
               and x['arm']==r['arm'] and float(x['ghz'])==10)
        assert r['fields']==c['fields'] and r['mesh']==c['mesh']
        v=next(x for x in refs if x['group']=='range' and x['case']==r['case']
               and x['arm']==r['arm'] and float(x['ghz'])==10)
        same(v['peak'],r['peak'])
        assert v['reference']==r['reference']
        print('10 GHz',r['case'],r['arm'],hits([r],['phys_misses','eq_misses','field_misses']))


def checks():
    assert len(table('suite'))==2 and all(int(r['passed'])==188 for r in table('suite'))
    null=table('nulls')
    assert len(null)==12
    for r in null:
        assert int(r['dark'])>0 and float(r['minimum'])<1.e-5
        assert int(r['dark_misses'])==0 and float(r['phase'])<=1e-5 and float(r['db'])<=1e-5
    phy=table('bistatic')
    assert len(phy)==24
    for r in phy:
        d=next(z for z in phy if z['case']==r['case'] and z['arm']=='dense')
        assert float(r['peak'] or 0)<=1e-10
        for k in ['reciprocity','min_ratio','max_ratio']:
            assert abs(float(r[k])-float(d[k]))<1e-10
    print('bistatic worst field',max(float(t['peak'] or 0) for t in phy))
    print('null minimum amplitude / peak',min(float(t['minimum']) for t in null))


if __name__=='__main__':
    inventory()
    timing(audit())
    checks()
    print("Published summary checks passed. Review numerical exceptions separately.")
