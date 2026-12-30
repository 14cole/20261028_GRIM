"""Numerical evidence only. Never imports the solver. Run after screening and timing."""
import json,csv
from pathlib import Path
from functools import lru_cache
import numpy as np
root=Path(__file__).resolve().parent
cases=json.loads((root/'cases.json').read_text())|json.loads((root/'holdout.json').read_text())
def db(a):
    return 20*np.log10(np.maximum(abs(a),1.e-290))
def peak(a):return np.max(abs(a),axis=-1,keepdims=True)
def valid(a,b,tol):
    return (np.isfinite(a)&np.isfinite(b)&(abs(b)>0)&(abs(a)>0)&
        (abs(db(a/b))<=.1)&(abs(a/b-1)<=tol))
def ident(t,f,step=5):
    return f'{t}_{f:g}'+('_half' if step==.5 else '')
@lru_cache(maxsize=None)
def truth(t,f,step=5):
    key=f'{t}_{f:g}'
    base=root/'extra' if t=='F' else root/'fem'/'out'
    bdir=root/'extra' if t=='F' else root/'boundary'
    def fem(code):return np.load(base/(f'{key}_{code}'+('_half' if step==.5 else '')+'.npz'))
    def layers(code):return np.load(bdir/(('dense_' if step==.5 else '')+f'{key}_{code}.npy'))
    lo=fem(54);hi=fem(64)
    a=lo['filled'];b=hi['filled']
    c=layers(160)[0];d=layers(320)[0]
    assert a.shape==b.shape==c.shape==d.shape==(2,len(hi['angles']))
    assert np.array_equal(hi['angles'],np.arange(0.,180.0001,step))
    sem=valid(a,b,.01);bem=valid(c,d,.005)
    agree=abs(db(b/d))<=.2
    ok=sem&bem&agree
    checks=[]
    for i,p in enumerate(['HH','VV']):
        row=dict(tag=t,f=f,step=step,pol=p,resolved=int(sum(ok[i])),n=b.shape[1],
            failed_sem=int(sum(~sem[i])),failed_bem=int(sum(~bem[i])),disagree=int(sum(~agree[i])))
        for label,z,w in [('sem',a[i],b[i]),('bem',c[i],d[i]),('cross',d[i],b[i])]:
            row[label+'_db']=max(abs(db(z/w)))
            row[label+'_local_pct']=100*max(abs(z/w-1))
            row[label+'_peak_pct']=100*max(abs(z-w))/max(abs(w))
        row['relative_to_intact_db']=float(db(max(abs(b[i]))/max(abs(hi['plain'][i]))))
        row['weakest_db']=float(db(min(abs(b[i]))/max(abs(b[i]))))
        checks.append(row)
    return b,d,ok,hi['angles'],checks

def file(t,f,directory,mode,cap=8,step=5,unit='meters'):
    return root/directory/f'{t}_{f:g}_{mode}{cap}_{unit}_{step:g}.json'
def selected(t,f,directory):
    for cap in (8,4,2,1):
        mode='study' if cap==8 and directory=='raw' else 'match'
        path=file(t,f,directory,mode,cap)
        if not path.exists():return None
        m=json.loads(path.read_text())
        if m.get('match',{}).get('signal_check'):return path
        if m.get('fill',{}).get('factor')==1:break
    return None
def metrics(path,channel,method,group):
    m=json.loads(path.read_text())
    t,f,step=[m[k] for k in ('tag','f','step')]
    r,second,ok,angles,checks=truth(t,f,step)
    data=np.load(path.with_suffix('.npz'))
    assert np.array_equal(angles,data['angles'])
    z=data[channel+'_diff']
    assert np.array_equal(z,data['fill']-data[channel]) and np.isfinite(z).all()
    if channel=='match':
        assert m['match']['equal'] and m['fill']['candidate'] and m['match']['candidate']
        a,b=data['fill_edges'],data['match_edges']
        assert np.array_equal(a[np.lexsort(a.T[::-1])],b[np.lexsort(b.T[::-1])])
    assert m['fill']['cert'] and m[channel]['cert']
    out=[]
    for i,pol in enumerate(('HH','VV')):
        pk=max(abs(r[i]));d=db(z[i]/r[i]);depth=-db(r[i]/pk)
        pct=100*abs(abs(z[i])-abs(r[i]))/pk
        comp=100*abs(z[i]-r[i])/pk
        head=dict(group=group,method=method,tag=t,f=f,step=step,pol=pol,
            path=str(path.relative_to(root)),cap=m['cap'],gate=m[channel]['signal_check'],
            ref_fill=m['fill']['ref'],ref_plain=m[channel]['ref'],n_fill=m['fill']['panels'],
            n_plain=m[channel]['panels'],cond=m['fill']['cond'],peak_B=pk)
        for j,theta in enumerate(angles):
            if not ok[i,j]:continue
            out.append(dict(head,angle=theta,depth=depth[j],ref_B=abs(r[i,j]),result_B=abs(z[i,j]),
                err_db=d[j],err_vs_boundary_db=db(z[i,j]/second[i,j]),
                mag_pct=pct[j],complex_pct=comp[j],fail=abs(d[j])>3))
    return out
def save(name,rows):
    if not rows:return
    with (root/(name+'.csv')).open('w',newline='') as stream:
        w=csv.DictWriter(stream,fieldnames=rows[0],lineterminator='\n');w.writeheader()
        for row in rows:w.writerow({k:format(v,'.12g') if isinstance(v,float) else v for k,v in row.items()})
def summarize(rows):
    out=[]
    for limit in (20,30,40,60,1000):
        sub=[r for r in rows if r['depth']<=limit]
        if not sub:continue
        m=max(sub,key=lambda a:abs(a['err_db']))
        out.append(dict(group=m['group'],method=m['method'],pol=m['pol'],depth_limit=limit if limit<1000 else 'all',
            pairs=len(set((a['tag'],a['f']) for a in sub)),n=len(sub),misses=sum(a['fail'] for a in sub),
            bad_pairs=len(set((a['tag'],a['f']) for a in sub if a['fail'])),
            worst_case=m['tag'],GHz=m['f'],angle=m['angle'],abs_reference=m['ref_B'],abs_result=m['result_B'],
            signed_error_db=m['err_db'],below_peak_db=m['depth'],mag_error_pct=m['mag_pct'],
            complex_error_pct=m['complex_pct'],max_complex_pct=max(r['complex_pct'] for r in sub),
            worst_vs_boundary=max(abs(r['err_vs_boundary_db']) for r in sub)))
    return out
def aggregate(data,keys):
    sets={}
    for r in data:sets.setdefault(tuple(r[k] for k in keys),[]).append(r)
    return [v for rows in sets.values() for v in summarize(rows)]
def score():
    records=[];checks=[];attempts=[]
    for t,f,step in [(t,f,5) for t,c in cases.items() for f in c[-1]]+[('A',3,.5)]:
        group='dense' if step==.5 else 'holdout' if t=='F' else 'original'
        try:checks+=truth(t,f,step)[-1]
        except FileNotFoundError:
            print('pending references',t,f,step);continue
        if step==5:
            old=file(t,f,'raw','study')
            jobs=[('automatic','base',old),('shared','match',old),('graded_first','match',file(t,f,'lip32','match')),
                  ('graded','match',selected(t,f,'lip32'))]
            if t!='F':jobs+=[('shared_checked','match',selected(t,f,'raw'))]
        else:
            jobs=[]
            for label,role in [('automatic','base'),('shared','replay'),('graded','graded')]:
                j=root/'cost'/f'{t}_{f:g}_0.5_{role}.json'
                if not j.exists():continue
                cap=json.loads(j.read_text())['caps'][-1]
                channel='base' if role=='base' else 'match'
                jobs.append((label,channel,file(t,f,'cost/'+role,channel,cap,.5)))
        for method,channel,path in jobs:
            status='missing or no acceptable pair';gate=None
            if path is not None and path.exists():
                m=json.loads(path.read_text());status=m.get('reason','')
                if channel in m:
                    status='scored';gate=m[channel]['signal_check']
                    records+=metrics(path,channel,method,group)
            attempts.append(dict(group=group,tag=t,f=f,method=method,gate=gate,status=status,path=str(path.relative_to(root)) if path else ''))
    save('angles',records);save('references',checks);save('availability',attempts)
    sub=aggregate(records,['group','method','pol'])
    save('summary',sub);save('by_frequency',aggregate(records,['group','method','pol','tag','f']))
    for r in sub:
        if r['depth_limit'] in [30,'all']:
            print('%-8s %-15s %s %3s  %2d cases %3d/%3d misses  %+10.5f dB %s %g GHz %5.1f deg %.2f down %.4g%% peak'%(
                r['group'],r['method'],r['pol'],r['depth_limit'],r['pairs'],r['misses'],r['n'],r['signed_error_db'],
                r['worst_case'],r['GHz'],r['angle'],r['below_peak_db'],r['mag_error_pct']))
    for r in attempts:
        if r['status']!='scored':print('unscored',r['method'],r['tag'],r['f'],r['status'])
    unresolved=sum(r['n']-r['resolved'] for r in checks)
    print('unresolved angles',unresolved)
    for g in ['ABCDE','F']:
        a=[r for r in checks if r['tag'] in g]
        if a:print(g,'reference maxima',[(k,round(max(r[k] for r in a),6)) for k in ['sem_db','bem_db','cross_db','cross_peak_pct']])
if __name__=='__main__':score()
