"""Summarize compact per-process records. Run from the study directory."""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from cases77 import *
from series import series
import shapes

partial='partial' in sys.argv
dest=Path('q/results')
dest.mkdir(exist_ok=True)
def read(p):
    return json.loads(p.read_bytes())
def fields(p,d):
    v=np.load(p,allow_pickle=False)
    assert v.shape==(361,2) and np.all(np.isfinite(v))
    assert hashlib.sha256(np.ascontiguousarray(v).tobytes()).hexdigest()==d['fields']
    return v
def save(name,rows):
    if not rows:return
    with (dest/(name+'.csv')).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0]),lineterminator='\n')
        w.writeheader()
        w.writerows(rows)
def detail(d):
    stages=d['stages']
    parts=d['parts']
    def numbers(key):return [a.get(key) or 0 for a in parts]
    return dict(n=d['n'],backend=d['backend'],condition=d['condition'],rss_MiB=d['peak'],
            solve_s=d['seconds'],compressed_assembly_s=stages.get('compressed_assembly',0),
            hmatrix_s=stages.get('hmatrix_assembly',0),basis_s=stages.get('nested_bases',0),
            factor_s=stages.get('factorization',0),max_rank=max(numbers('max_rank'),default=0),
            retained_sum_MiB=sum(numbers('retained_bytes'))/1048576,
            coefficients=sum(numbers('geometry_coefficients')),rhs=d['rhs'],
            field_sha=d['fields'],scene_sha=d['scene'])
def peak(y,x):
    return float((abs(y-x)/abs(x).max(axis=0)).max())
def audit():
    summaries=[]
    sets=dict(large=large,audit=panel+extra+poly,series=["cyl192","cyl768"],threads=panel[::3],project=panel[1::4],tile=panel[:3])
    for group,keys in sets.items():
        for name in keys:
            d=Path('data',group,name)
            if partial and not (d/'ref.json').exists():continue
            ref=read(d/'ref.json')
            v=fields(d/'ref.npy',ref)
            for label in ['main','rc']:
                row=read(d/(label+'.json'))
                assert row['quality'] and ref['quality'] and row['mesh']==ref['mesh']
                assert row['scene']==ref['scene'] and row['n']==ref['n']
                assert all(b['b']==r['b'] and b['shape']==r['shape'] for b,r in zip(row['batches'],ref['batches']))
                x=fields(d/(label+'.npy'),row)
                if label=="main":base=x;before=row
                assert before["fields"]==row["fields"] and before["batches"]==row["batches"],(group,name)
                error=ref['comparisons'][label]
                assert abs(peak(x,v)-error['peak'])<1e-18
                n=sum(b['shape'][1] for b in ref['batches'])
                assert n==722
                checks=np.array([b['audit'][label] for b in ref['batches']])
                summaries.append(dict(group=group,case=name,arm='stock' if label=='main' else 'rc',
                    threads=row['threads'],columns=n,batch_hash=hashlib.sha256(json.dumps(row['batches'],sort_keys=True).encode()).hexdigest(),physical=max(checks[:,0]),equilibrated=max(checks[:,1]),
                    physical_fail=int(sum(checks[:,2])),equilibrated_fail=int(sum(checks[:,3])),
                    **error,vs_prior=peak(x,base),**detail(row),mesh=row['mesh']))
    if not partial:assert len(summaries)==110
    save('audit',summaries)
    for label in ['stock','rc']:
        rows=[r for r in summaries if r['arm']==label]
        print('audit',label,len(rows),sum(r['columns']for r in rows),
              {k:'%.4g'%max(r[k] for r in rows)for k in ('physical','equilibrated','peak','db','phase','vs_prior')},
              sum(r[k] for r in rows for k in ('physical_fail','equilibrated_fail','misses')))
        for r in rows:
            if r['physical_fail']+r['equilibrated_fail']+r['misses']:print('exception',r['group'],r['case'],label)
def physics():
    rows=[]
    for p in sorted(Path('data/phy').glob('*-candidate.json')):
        r=read(p);ref=read(p.with_name(p.name.replace('candidate','ref')))
        rows.append(dict(case=p.name.split('-')[0],n=r['n'],**r['vs_ref'],reference_reciprocity=max(ref['reciprocity']),
                  reciprocity=max(r['reciprocity']),ratio_min=min(r['scatter_extinction_min']),ratio_max=max(r['scatter_extinction_max']),
                  ratio_change=max(abs(np.array(r[k])-ref[k]).max() for k in ('scatter_extinction_min','scatter_extinction_max'))))
    save('bistatic',rows)
    assert len(rows)==8
    print('bistatic',len(rows),max(r['peak'] for r in rows),max(r['ratio_change'] for r in rows))
    truth=series(24)
    assert abs(truth-series(32)).max()<1e-13
    rows=[]
    for p in sorted(Path('data/series').glob('*/ref.json'))+[Path('data/audit/cyl384/ref.json')]:
        for name in ['ref','main','rc']:
            x=np.load(p.parent/(name+'.npy'),allow_pickle=False)
            vv,hh=np.max(abs(x/truth-1),axis=0)
            rows.append(dict(case=p.parent.name,arm={'ref':'dense','main':'stock','rc':'rc'}[name],vv=vv,hh=hh))
    save('cylinders',rows)
    if not partial:assert len(rows)==9
    print('series',[(r['case'],'%.3g'%max(r['vv'],r['hh'])) for r in rows if r['arm']=='rc'])
def timings(group,arms,cases):
    rows=[]
    for d in sorted(Path('data',group).glob('*/0')):
        k=d.parent.name
        if not (d/'stock0.json').exists():continue
        a=read(d/'stock0.json')
        base=fields(d/'stock0.npy',a)
        for p in sorted(d.glob('*.cost')):
            met=read(p)
            doc=read(p.with_suffix('.json'))
            assert doc['quality'] and doc['scene']==a['scene'] and doc['mesh']==a['mesh']
            assert doc['seeds']==a['seeds'] and doc['threads']==a["threads"]
            x=fields(p.with_suffix('.npy'),doc)
            rows.append(dict(case=k,arm=doc['arm'],rep=int(p.stem[-1]),vs_prior=peak(x,base),threads=doc["threads"],mesh=doc["mesh"][0],
                             **met,**detail(doc)))
    save(group,rows)
    if not rows:return
    if not partial:
        assert len(rows)==expected[group]
        assert not list(Path('data',group).rglob('*.failed'))
    print(group,len(rows),'worst relative difference',max(r['vs_prior']for r in rows))
    metrics=['wall','cpu','solve_s','hmatrix_s','factor_s','rss_MiB','max_rank','retained_sum_MiB','coefficients','rhs']
    med=[]
    for k in cases:
        blocks=[[r for r in rows if r['arm']==l and r['case']==k] for l in arms]
        if not all(blocks):continue
        bycase=dict(case=k,n=blocks[0][0]['n'])
        for name,block in zip(arms,blocks):
            bycase[name+'_count']=len(block)
            for c in metrics:
                bycase[name+'_'+c]=float(np.median([r[c]for r in block]))
        for a in arms[:-1]:
            for c in metrics[:6]:
                x=bycase[a+'_'+c]
                bycase[a+'_to_rc_'+c+'_pct']=100*(bycase['rc_'+c]/x-1) if x else 0
        med.append(bycase)
    if not med:return
    save(group+'_'+arms[0]+'_medians',med)
    print(len(med), 'cases', sum(r['field_sha']!=next(a['field_sha'] for a in rows if a['case']==r['case'] and a['arm']=='stock')for r in rows),'unequal digests')
    for a in arms:
        v=np.array([[r[a+'_'+c] for c in metrics[:6]]for r in med])
        if a==arms[0]:base=v
        print(a,'sums wall/cpu/solve/assembly/factor/RSS',v.sum(axis=0).round(2),'change',np.round(100*(v.sum(axis=0)/base.sum(axis=0)-1),2),'wins',(v<base).sum(axis=0),'peak',v[:,-1].max())
    for m in med:
        print(m['case'],m['n'],*[round(m[arms[0]+'_to_rc_'+c+'_pct'],2) for c in ('wall','hmatrix_s','rss_MiB')])
expected=dict(time=152,variants=48,multi=32)
if __name__=='__main__':
    audit()
    if not partial:physics()
    if not partial:
        rows=[]
        for name in ["metal","pair","magnet","coat"]:
            a,b=[read(Path("data/deep")/("null-"+name+"-"+k+"-compressed.json")) for k in ["stock","rc"]]
            assert a["reference"]==b["reference"] and a["digest"]==b["digest"]
            rows.append(b)
        save("null",rows)
    timings('time',['rc1','stock','rc'],panel)
    timings('time',['stock','rc'],large)
    timings('variants',['stock','wave','rc'],panel[::2])
    timings('multi',['stock','rc'],['fin','prism','insert','loose'])
