"""Reconstruct all supplementary summary tables from portable records."""
import numpy as np
import json,hashlib
from pathlib import Path
from statistics import median
from score import load,scores,write,physics
def rows(folder,case,arms):
    out={}
    for trial in arms:
        key=folder+'/'+case+'-'+trial
        rec=json.load(open(key+'.json'))
        values=np.load(key+'.npz',allow_pickle=False)
        assert hashlib.sha256(values['fields'].tobytes()).hexdigest()==rec['digest']
        out[trial]=rec,values
    return out
def cost(r):
    return dict(gate=r['gate'],cond=r['cond'],backend=r['backend'],requests=r.get('requests',0),
        op_rank=max([o['max_rank'] for o in r.get('ops',[])]+[0]),i_rank=r.get('irank',0),
        MiB=sum(o['retained_bytes'] for o in r.get('ops',[]))/2**20)
def times(profiles=('typical','metal','poly','dense','parallel','nested')):
    for tag in profiles:
        d={}
        metrics={}
        for arm in ['direct','spectral']:
            key='timing/'+tag+'-'+arm
            a=np.load(key+'.npy',allow_pickle=False)
            runs=[json.load(open(key+'-'+str(i)+'.json')) for i in range(1,5)]
            assert all(r['gate'] and r['digest']==hashlib.sha256(a.tobytes()).hexdigest() for r in runs)
            assert all(cost(r)==cost(runs[0]) for r in runs)
            d[arm]=a,runs
            agg=dict(seconds=[r['seconds'] for r in runs],rss=[r['rss'] for r in runs],
                cpu=[r['cpu'] for r in runs],far=[r['stages']['far_field'] for r in runs],
                assembly=[r['stages'].get('hmatrix_assembly',r['stages']['operators']) for r in runs],
                factor=[r['stages']['factorization'] for r in runs])
            for k,v in agg.items():metrics[k+'_'+arm]=median(v)
        a,u=d['direct'];b,v=d['spectral']
        assert all(not r['trace'] for r in u) and all(r['trace'] for r in v)
        assert cost(u[0])==cost(v[0])
        delta=[100*(y['seconds']/x['seconds']-1) for x,y in zip(u,v)]
        yield dict(tag=tag,case=u[0]['case'],threads=u[0]['threads'],n=u[0]['unknowns'],inc=u[0]['incidents'],obs=u[0]['obs'],
            samples=max(z[1] for z in v[0]['trace']),paired_wins=sum(x<0 for x in delta),best=min(delta),worst=max(delta),
            time_pct=100*(metrics['seconds_spectral']/metrics['seconds_direct']-1),
            rss_pct=100*(metrics['rss_spectral']/metrics['rss_direct']-1),**metrics,**cost(u[0]),**scores(b,a))

def tighter():
    for tag in sorted(p.stem[:-3] for p in Path('extra').glob('*-lu.json')):
        records=rows('extra',tag,('w','h','q','t','lu'))
        ref,base=records['lu']
        case=ref['case']
        for t in ('w','h','q','t'):
            r,v=records[t]
            assert np.array_equal(v['inc'],base['inc']) and np.array_equal(v['obs'],base['obs'])
            if r['n']==736 and t=='w':
                assert np.array_equal(base['fields'],load(case+'-dense')[2])
                assert np.array_equal(v['fields'],load(case+'-weighted')[2])
            checks=[x for x in ref['checks'] if x['trial']==t]
            assert len(checks)==2
            yield dict(tag=tag,trial=t,target=r['ops'][0]['tolerance'],**cost(r),rss=r['rss'],seconds=r['seconds'],
                physical=max(max(x['total'][0]) for x in checks),eq=max(max(x['total'][1]) for x in checks),
                retained_eq=max(max(x['retained'][1]) for x in checks),op_eq=max(max(x['operator'][1]) for x in checks),
                **scores(v['fields'],base['fields']),**physics(v['fields'],v['inc'],v['obs']))

def monostatic():
    for tag in sorted(p.stem[:-3] for p in Path('mono').glob('*-lu.json')):
        controls=rows('mono',tag,('coarse','mid','s','d','w','lu'))
        ref,g=controls['lu']
        angles=g['angles'];a=g['fields']
        p=json.load(open('mono/'+tag+'-points.json'))
        j=np.searchsorted(angles,p['theta']);pol=p['pol']
        assert len(ref['checks'])==12
        for t in ('coarse','mid','s','d','w','lu'):
            r,v=controls[t];b=v['fields']
            assert np.array_equal(angles,v['angles'])
            c=[x for x in ref['checks'] if x['trial']==t]
            if c:assert sum(x['cols'] for x in c)==2*len(a)
            yield dict(case=tag,trial=t,unknowns=r['unknowns'],f=p['f'],theta=p['theta'],pol=['VV','HH'][pol],
                level=abs(b[j,pol])/abs(a[:,pol]).max(),**cost(r),rhs=r['rhs'],
                physical=max((x['physical'] for x in c),default=''),eq=max((x['eq'] for x in c),default=''),
                misses=sum(x['misses'] for x in c),**scores(b[None],a[None]))
if __name__=='__main__':
    for f,k in [(times,'timings'),(tighter,'fits'),(monostatic,'monostatic')]:write(k,list(f()))
