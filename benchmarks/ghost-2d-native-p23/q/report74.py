"""Summarize compact per-process records. Run from the study directory."""
import csv, hashlib, json, sys
from pathlib import Path
import numpy as np
from panel import primary,cross,linear,stress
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
    sets=dict(audit=primary+cross+linear,extra=stress,
              series=['circle%d_%d'%(p,n) for p in [2,3] for n in [80,160,320]],
              threads=primary[::3],project=primary[1::4],tile=primary[4:7])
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
                if label=='main':base=x
                error=ref['comparisons'][label]
                assert abs(peak(x,v)-error['peak'])<1e-18
                n=sum(b['shape'][1] for b in ref['batches'])
                assert n==722
                checks=np.array([b['audit'][label] for b in ref['batches']])
                summaries.append(dict(group=group,case=name,arm='stock' if label=='main' else 'rc',
                    threads=row['threads'],columns=n,physical=max(checks[:,0]),equilibrated=max(checks[:,1]),
                    physical_fail=int(sum(checks[:,2])),equilibrated_fail=int(sum(checks[:,3])),
                    **error,vs_RC1_compressed=peak(x,base),**detail(row),mesh=row['mesh']))
    save('audit',summaries)
    for label in ['stock','rc']:
        rows=[r for r in summaries if r['arm']==label]
        print('audit',label,len(rows),sum(r['columns']for r in rows),
              {k:'%.4g'%max(r[k] for r in rows)for k in ('physical','equilibrated','peak','db','phase','vs_RC1_compressed')},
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
    print('bistatic',len(rows),max(r['peak'] for r in rows),max(r['ratio_change'] for r in rows))
    truth=series(24)
    assert abs(truth-series(32)).max()<1e-13
    rows=[]
    for p in sorted(Path('data/series').glob('*/ref.json')):
        for name in ['ref','main','rc']:
            x=np.load(p.parent/(name+'.npy'),allow_pickle=False)
            vv,hh=np.max(abs(x/truth-1),axis=0)
            rows.append(dict(case=p.parent.name,arm={'ref':'dense','main':'stock','rc':'rc'}[name],vv=vv,hh=hh))
    save('cylinders',rows)
    if not partial:assert len(rows)==18
    print('series',[(r['case'],'%.3g'%max(r['vv'],r['hh'])) for r in rows if r['arm']=='rc'])
def timings(group):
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
            assert doc['seeds']==a['seeds'] and doc['threads']==a['threads']==1
            x=fields(p.with_suffix('.npy'),doc)
            rows.append(dict(case=k,arm=doc['arm'],rep=int(p.stem[-1]),vs_RC1=peak(x,base),
                             **met,**detail(doc)))
    save(group,rows)
    if not rows:return
    if not partial:
        assert len(rows)==(176 if group=='time' else 16)
        assert not list(Path('data',group).rglob('*.failed'))
    print(group,len(rows),'worst relative difference',max(r['vs_RC1']for r in rows))
    def groupby(names,arms):
        cols=['wall','solve_s','hmatrix_s','basis_s','factor_s','rss_MiB']
        table=[]
        for k in names:
            blocks=[[r for r in rows if r['arm']==l and r['case']==k] for l in arms]
            if not all(blocks) or len(set(map(len,blocks)))>1:continue
            table.append([[np.median([r[c]for r in block])for c in cols]for block in blocks])
        if not table:return
        m=np.array(table);t=m.sum(axis=0)
        print(len(m),arms,'total s',t[:,0].round(2),'max rss',m[:,:,-1].max(axis=0).round(1))
        for i,arm in enumerate(arms[1:],1):
            print(arm,'change %',np.round((t[i]/t[0]-1)*100,2),'wins',int((m[:,i,0]<m[:,0,0]).sum()))
    if group=='time':
        for cases in (primary,primary[::2],primary[1::2]):groupby(cases,['stock','wave','poly','rc'])
        groupby(linear,['stock','rc'])
    else:groupby(sorted({r['case'] for r in rows}),['stock','rc'])
if __name__=='__main__':
    audit()
    physics()
    for group in ['time','scale']:timings(group)
