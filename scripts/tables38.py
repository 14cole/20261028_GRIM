"""Recreate scorecards from compact evidence, check identities, timings and convergence."""
from runner38 import *
import statistics,io,csv,math,hashlib

def save(name,header,rows):
    out=io.StringIO()
    w=csv.writer(out,lineterminator='\n')
    w.writerow(header.split())
    for row in rows:
        assert len(row)==len(header.split()),(name,row)
        w.writerow(row)
    path=Path(name+'.csv')
    if '--write' in sys.argv:path.write_text(out.getvalue())
    else:assert out.getvalue()==path.read_text(),path
def raw(t):return load('raw/'+t+'.gz')
def arr(r):
    x=decode(r)
    assert x.shape==(361,2) and np.isfinite(x).all()
    if 'digest'in r:assert hashlib.sha256(x.tobytes()).hexdigest()==r['digest']
    return x
def err(m):return [*m['rel'],m['db'],m['phase'],m['low'],m['absolute']]
def intro(r):
    assert r['backend']=='cpu' and np.isfinite(r['condition'])
    assert (r['condition']<=1e6)==r['gate']
    assert r['form']=='base' or set(r['changed'])=={'TE','TM'}
    return [r[k] for k in 'family core loss f n p variant form condition gate'.split()]
fields='family eps loss GHz panels_per_boundary degree geometry coupling condition gate'
labels='VV HH dB phase_deg below80 absolute_low'

def reference():
    ref={r['family']:arr(r) for r in raw('reference')}
    assert len(ref)==2
    for r in raw('reference')+raw('circles'):
        assert max(r['rows'][-1]['difference']['rel'])<1.e-10
        if r['family']=='ring':
            assert max(r['rows'][-1]['series']['rel'])<1.e-11
    for r in raw('physics'):
        assert max(r['rigid']['rel'])<1.e-9
        for c in r['checks']:
            assert max(c['reciprocity'],c['net_flux'],c['incident_check'])<1.e-9
    line=raw('line')
    assert len(line)==2
    for r in line:
        assert r['quadratic']['withheld']<1.e-4
        assert r['quadratic']['polynomial']>.01
    assert abs(line[0]['quadratic']['center']-line[1]['quadratic']['center'])<1.e-4
    save('band','nodes offset_MHz peak_VV peak_HH change_VV change_HH',[[r['n'],*t] for r in line for t in r['response']])
    return ref

def physics(ref):
    a={r['name']:r for r in raw('primary')}
    b={r['name']:r for r in raw('extra')}
    assert len(a)==31 and len(b)==16
    rows=[]
    for name,r in sorted(a.items()):
        x=arr(r)
        m=metric(x,ref[r['family']])
        base=arr(a[r['family']+'p1'])
        rows.append([name,*intro(r),*err(m),*metric(x,base)['rel']])
    for name,r in sorted(b.items()):
        rows.append([name,*intro(r),*err(r['vs']),'',''])
    save('mesh','case '+fields+' '+labels+' vs_initial_VV vs_initial_HH',rows)
    for x,y in [('skewp1','skewp2'),('skewp1','core'),('skewp1','shell')]:
        assert a[x]['geom']==a[y]['geom']
    assert max(metric(arr(a['skewp2fixed']),arr(a['skewp3']))['rel'])<.001
    if '--previous' in sys.argv:
        path=Path(sys.argv[sys.argv.index('--previous')+1])
        for k,base in [('skew','skew2'),('lobes','lobes0')]:
            old=load(path/('raw/'+base+'.gz'))
            assert a[k+'p1']['digest']==old[0]['digest']
            assert a[k+'double']['digest']==old[1]['digest']
            assert a[k+'p2']['digest']==old[3]['digest']
            if k=='skew':assert a['skewfine']['digest']==old[2]['digest']
        print('7 matched prior dense digests')
    grid={r['name']:r for r in raw('survey')}
    assert len(grid)==22 and max(max(r['reference']['rel']) for r in grid.values())<1.e-8
    save('survey','case arm '+fields+' '+labels+' ref_change_VV ref_change_HH',
        [[name,label,*intro(r),*err(r['vs']),*row['reference']['rel']] for name,row in sorted(grid.items()) for label,r in row['table'].items()])
    for tag in ['flip','mean','joint']:
        for k in (0,1):
            ratios=[t['table']['base']['vs']['rel'][k]/t['table'][tag]['vs']['rel'][k] for t in grid.values()]
            print(tag,k,'improved',sum(j>1 for j in ratios),'median factor',round(statistics.median(ratios),3))
    assert grid['offset0']['table']['base']['digest']==a['skewp1']['digest']
    assert grid['offset0']['table']['joint']['digest']==b['328p1_mean_core']['digest']
    assert all(t['table']['base']['condition']>t['table']['flip']['condition'] for t in grid.values())
    return dict(base=a['skewp1'],mean=a['skewmean'],flip=a['core'],joint=b['328p1_mean_core'],
                double=a['skewdouble'],joint2=b['656p1_mean_core'],jointP2=b['328p2_mean_core'])

def groups():
    study=raw('group')
    controls=raw('controls')
    assert len(study)==36 and len(controls)==14
    regs={(r['id'],r['candidate']):r for r in study+controls}
    assert len(regs)==50
    rows=[]
    for (key,m),r in sorted(regs.items()):
        assert [q['columns'] for q in r['checks']]==[256,105,256,105]
        assert m=='dense' or r['backend']=='cpu_hmatrix'
        c=[q['total'] for q in r['checks']]
        rows.append([key,m,r['case'],r['n'],r['v'],r['form'],r['fit_seed'],r['condition'],r['gates'],
            max(q[0] for q in c),max(q[1] for q in c),sum(q[2] for q in c),sum(q[3] for q in c),
            r['over'],*r['field'],r['db'],r['phase'],r['retained'],max(r['ranks'],default=0),r['inverse'],r['requests'],
            *r.get('physical_reference',{}).get('rel',['',''])])
    save('compression','key arm case panels geometry coupling fit_seed condition gate physical_BE equilibrated_BE phys_miss eq_miss field_miss dense_VV dense_HH dB deg retained_MiB rank inverse counter_sum smooth_VV smooth_HH',rows)
    for a in ['Wq','grouped']:
        z=[r for r in study if r['candidate']==a]
        print(a,len(z),sum(r['over'] for r in z),sum(x['total'][3] for r in z for x in r['checks']),sum(r['gates'] for r in z))
    return regs

def times(a,regs):
    from collections import defaultdict
    sets=defaultdict(list)
    for r in raw('time'):
        assert a[r['name']]['digest']==r['digest']
        sets[r['name']].append(r)
    for r in raw('gtime'):
        assert regs[r['id'],r['candidate']]['digest']==r['digest']
        sets[r['id']+'_'+r['candidate']].append(r)
    for r in raw('equal'):
        assert r['digest']==next(t['digest'] for t in raw('stress')[1:] if t['n']==r['n'] and t['p']==r['p'] and t['form']=='core' and t['variant']=='mean')
        sets[r['name']].append(r)
    assert len(raw('equal'))==4
    assert len(raw('time'))==25 and len(raw('gtime'))==16
    out=[]
    for name,z in sets.items():
        med=lambda field:statistics.median(r[field] for r in z)
        timer=lambda k:statistics.median(r['stages'].get(k,0.) for r in z)
        assembly='operators' if z[0]['backend']=='cpu' else 'hmatrix_assembly'
        out.append([name,len(z),med('wall'),min(r['wall'] for r in z),max(r['wall'] for r in z),
                    med('cpu') if 'cpu' in z[0] else '',med('rss'),assembly,timer(assembly),timer('factorization'),timer('condition_estimation')])
    save('cost','case repeats median_s min_s max_s cpu_s peak_MiB assembly_timer assembly_s factor_s condition_s',out)
    print('45 timed hashes verified')

def main():
    assert __debug__
    ref=reference()
    perf=physics(ref)
    if '--partial' in sys.argv:return
    stress=raw('stress')
    assert len(stress)==9 and max(stress[0]['reference']['rel'])<1.e-8
    save('stress',fields+' '+labels,[[*intro(r),*err(r['vs'])] for r in stress[1:]])
    regs=groups()
    if '--audit' not in sys.argv:times(perf,regs)
if __name__=='__main__':main()
