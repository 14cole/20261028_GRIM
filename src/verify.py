"""Offline artifact verification. No GHOST, native binaries, network or executable patches required."""
from pathlib import Path
import math,hashlib,json,os,csv,sys
import numpy as np
from score import collect,spec
from tables import tighter,monostatic,times
assert __debug__

def check_hashes():
    root=Path.cwd();targets=set()
    for line in Path('SHA256SUMS.txt').read_text().splitlines():
        h,p=line.split('  ',1);path=(root/p).resolve()
        assert root in path.parents and path not in targets and path.is_file()
        assert hashlib.sha256(path.read_bytes()).hexdigest()==h,p
        targets.add(path)
    print('Verified',len(targets),'files.')

def check_table(key,expected):
    with open(key+'.csv') as f:rowset=list(csv.DictReader(f))
    pairs=list(expected)
    assert len(pairs)==len(rowset)>0,key
    for x,y in zip(pairs,rowset):
        assert x.keys()==y.keys()
        for k,a in x.items():
            if str(a)==y[k]:continue
            # Allow small analytical series/DFT differences across scientific runtimes.
            assert math.isclose(float(a),float(y[k]),rel_tol=1e-7,abs_tol=4.e-14),(key,k,a,y[k])
    print(key,len(pairs))

def guarded(tags):
    for tag in tags:
        xs=[]
        for arm in ('direct','guarded'):
            ref='direct' if arm=='direct' else 'spectral'
            digest=json.loads(Path('timing/'+tag+'-'+ref+'-1.json').read_text())['digest']
            group=[]
            for trial in (1,2):
                r=json.loads(Path('guarded/'+tag+'-'+arm+'-'+str(trial)+'.json').read_text())
                assert r['digest']==digest and r['gate'] and r['trial']==trial and r['arm']==arm
                assert bool(r['trace'])==(arm=='guarded')
                group.append(r)
            xs.append(group)
        for j,(a,b) in enumerate(zip(*xs)):
            yield dict(tag=tag,pair=j+1,direct=a['seconds'],guarded=b['seconds'],time_pct=100*(b['seconds']/a['seconds']-1),
                       rss_direct=a['rss'],rss_guarded=b['rss'],projection_direct=a['stages']['far_field'],projection_guarded=b['stages']['far_field'])

def validate():
    all_cases=collect(spec)
    for key,rows in all_cases.items():check_table(key,rows)
    for row in all_cases['accuracy']:
        assert row['gate'] and row['projection_only']<1e-12
    assert len(all_cases['zeros'])==51
    assert all(min(x['left'],x['right'])>0 for x in all_cases['zeros'])
    check_table('timings',times())
    check_table('fits',tighter())
    check_table('monostatic',monostatic())
    with open('sector.csv') as file:
        sectors=list(csv.DictReader(file))
    assert len(sectors)==10
    for row in sectors:
        assert math.isclose(float(row['bare_over_sector'])*float(row['sector_peak_over_full']),float(row['bare_over_full']),rel_tol=1e-10)
        if float(row['half_width_deg'])<180:assert float(row['guard_over_sector'])==0
    print('sector',len(sectors))
    with open('extra/grain-688-lu.json') as base,open('correction/extra/grain-688-lu.json') as study:
        assert json.load(base)['digest']==json.load(study)['digest']
    for key in 'whqt':
        file='extra/grain-688-'+key+'.json'
        a=json.loads(Path(file).read_text());b=json.loads(Path('correction',file).read_text())
        assert a['requests']==b['requests'] and len(a['ops'])==len(b['ops'])==2
        for orig,fix in zip(a['ops'],b['ops']):
            for item in ('near_bytes','far_bytes','max_rank','validation_seed'):
                assert orig[item]==fix[item]
            # Overlay 01 reserves two real scaling vectors for each retained operator.
            assert fix['retained_bytes']-orig['retained_bytes']==16*a['unknowns']
    os.chdir('correction')
    try:check_table('fits',tighter())
    finally:os.chdir('..')
    check_table('guarded',guarded(('parallel','dense')))
    for arm,file in [('weighted','extra/grain-688-w.json'),('corrected','correction/extra/grain-688-h.json')]:
        ref=json.loads(Path(file).read_text())
        for i in (1,2):
            job=json.loads(Path('cost/'+arm+'-'+str(i)+'.json').read_text())
            assert job['gate'] and job['digest']==ref['digest'] and job['requests']==ref['requests']
    print('Offline evidence checks passed. The full residual and runtime claims require fresh solves.')
if __name__=='__main__':
    check_hashes()
    validate()
