"""Offline evidence checks. Python standard library only. Run with assertions enabled."""
from pathlib import Path
from statistics import median
from collections import defaultdict
import csv,json,math,hashlib
root=Path(__file__).resolve().parent
if not __debug__:raise SystemExit('Assertions must be enabled')
def validate_hashes():
    index=(root/'SHA256SUMS').read_text().splitlines()
    seen=set()
    for line in index:
        digest,filename=line.split('  ',1)
        p=root/filename
        assert root in p.resolve().parents and not p.is_symlink() and filename not in seen
        assert hashlib.sha256(p.read_bytes()).hexdigest()==digest,filename
        seen.add(filename)
    print('File checks',len(index))
def data(name):return json.loads((root/'results'/name).read_bytes())
def rows(name):
    with (root/'results'/name).open() as f:return list(csv.DictReader(f))
def validate():
    data0=data('audit.json')
    cases=(root/'plan').read_text().split()
    acc=rows('accuracy.csv')
    assert len(cases)==25 and len(acc)==88
    assert len({(r['case'],r['arm']) for r in acc})==len(acc)
    for r in acc:
        key,arm=r['case'],r['arm']
        t=data0[key]
        z=t[arm+'0']
        d=t['denseE'] if arm=='energy' and 'denseE' in t else t[r['reference'].split('-')[0]]
        ref=r['reference'].split('-')[1]
        for k in ('n','scene','mesh'):assert z[k]==d[k]==t['dense0'][k]
        assert d['fields']==t['dense0']['fields'] and z['quality'] and d['quality']
        assert z['backend']=='cpu_hmatrix' and d['backend']=='cpu'
        assert [b['shape'][1] for b in z['batches']]==[256,105,256,105]
        assert [b['b'] for b in z['batches']]==[b['b'] for b in d['batches']]
        if ref!=arm+'0':
            assert arm=='energy' and ref=='stock0'
            for k in ('fields','batches','seeds','rhs'):assert z[k]==t[ref][k]
        tests=[b['audit'][ref] for b in d['batches']]
        for i,name in enumerate(('physical','equilibrated','physical_misses','eq_misses')):
            assert float(r[name])==(max if i<2 else sum)(x[i] for x in tests)
        for k,v in d['comparisons'][ref].items():assert v==float(r[k]) and math.isfinite(v)
    for count,group in [(16,'panel'),(9,'stress')]:
        sub=[r for r in acc if (r['case'] in cases[:16] if count==16 else r['case'] in cases[16:])]
        for method in ('stock','local','energy','weighted','select'):
            a=[r for r in sub if r['arm']==method]
            if not a:continue
            assert len(a)==(6 if method in ('select','weighted') else count)
            nums=[sum(int(r[k]) for r in a) for k in ('physical_misses','eq_misses','misses')]
            if count==16:assert nums==[0,0,0]
            print(group,method,len(a)*722,'misses',nums,'maxima',*[format(max(float(r[k]) for r in a),'.3g') for k in ('physical','equilibrated','peak','db','phase')])
    for r in acc:
        if r['case']=='skew3000':print('12k',r['eq_misses'],r['equilibrated'],r['peak'])
    timing=rows('timing.csv')
    for study,count in [('local',48),('energy',12),('controlled',12),('prefit',12)]:
        pairs=defaultdict(dict)
        for r in timing:
            if r['study']==study:
                z=data0[r['case']][r['arm']+'0']
                assert z['fields']==r['fields']
                p=pairs[(r['case'],r['rep'])]
                assert r['arm'] not in p
                p[r['arm']]=r
        assert len(pairs)==count
        for k in ('solver_s','parent_s','assembly_s','factor_s','rss_mib','retained_mib','coeff'):
            method={'controlled':'energy','prefit':'select'}.get(study,study)
            baseline='weighted' if study=='prefit' else 'stock'
            values=[100*(float(a[method][k])/float(a[baseline][k])-1) for a in pairs.values()]
            print(study,k,'median / min / max %',*[round(f(values),3) for f in (median,min,max)])
    simple=rows('sweep.csv')
    enhanced=rows('sweep_rms.csv')
    assert len(simple)==582 and len(enhanced)==1746
    assert {(int(r['seed']),int(r['guess'])) for r in enhanced}=={(s,g) for s in range(20261017,20261035) for g in range(8,105)}
    for a,b in zip(simple,enhanced):
        for k in ('seed','guess','entries','base_true','base_misses'):assert a[k]==b[k]
    for panel in [simple,enhanced[:582],enhanced[582:]]:
        counts=[sum(int(r[k])>0 for r in panel) for k in ['base_misses','extra','accepted','final_misses']]
        print('Replay',len(panel),'failed/tried/kept/failed',counts,'extra %',round(100*sum(int(r['extra']) for r in panel)/sum(int(r['entries']) for r in panel),4),'max',max(float(r['final_true']) for r in panel))
    assert all(int(r['final_misses'])==0 for r in enhanced)
    for arm,lost in [('stock',74),('guard',0),('energy',0)]:
        a=[r for r in rows('rows.csv') if r['arm']==arm]
        assert len(a)==712 and sum(float(r['scaled'])>1.e-11 for r in a)==lost
    wing=data('wing.json')
    for a in wing.values():assert a['solve']['gate'] and a['delta_vs_tenth']['peak']<1.e-10
    ann=data('annulus.json')
    assert ann['series_delta']<1.e-13
    for m in ['dense','stock','local','energy','weighted']:
        a,b=[r for r in rows('annulus.csv') if r['arm']==m]
        for k in ('relative_vv','relative_hh'):assert 3.5<float(a[k])/float(b[k])<4.5
    p=data('physical.json')
    assert p['ref']['smooth']['peak']<p['mesh1500']['smooth']['peak']<p['mesh750']['smooth']['peak']
    print('Independent table checks passed')
if __name__=='__main__':
    validate_hashes()
    validate()
