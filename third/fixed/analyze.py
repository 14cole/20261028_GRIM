"""Only use archived fields and independent references. GHOST is not imported."""
from pathlib import Path
import json,sys,csv
import numpy as np
root=Path(__file__).resolve().parent
sys.path.insert(1,str(root.parents[1]/'paired'))
import score
def save(name,rows):
    if not rows:return
    with (root/name).open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=rows[0].keys(),lineterminator='\n')
        w.writeheader()
        for row in rows:w.writerow({k:format(v,'.12g') if isinstance(v,float) else v for k,v in row.items()})
methods={'fixed':('filled','intact'),'one':('filled','simple'),'lip32':('filled32','intact32'),'shared':('filled32','copy')}
def datafile(t,f,unit='meters',factor=1,subdir='data'):
    return root/subdir/f'{t}_{f:g}_{unit}_{factor:g}_screen.json'
def record(path):
    m=json.loads(path.read_text())
    t=m['tag'];f=m['f']
    r,b,ok,ang,checks=score.truth(t,f)
    d=np.load(path.with_suffix('.npz'))
    for label,(a,c) in methods.items():
        if label+'_diff' not in d:continue
        z=d[label+'_diff']
        assert np.array_equal(z,d[a]-d[c])
        same=np.array_equal(d[a+'_edges'],d[c+'_edges'])
        assert same==m[label+'_equal']
        db=score.db
        for i,p in enumerate(['HH','VV']):
            pk=max(abs(r[i]));delta=db(z[i]/r[i]);other=db(z[i]/b[i])
            for j,theta in enumerate(ang):
                if not ok[i,j]:
                    print('Unresolved',path,theta,p);continue
                yield dict(case=t,GHz=f,pol=p,method=label,unit=m['units'],density=m['factor'],
                           panels_filled=m[a]['n'],panels_intact=m[c]['n'],equal=same,
                           angle=theta,depth=max(0.,-db(r[i,j]/pk)),reference=abs(r[i,j]),observed=abs(z[i,j]),
                           db=delta[j],boundary_db=other[j],magnitude_pct=100*abs(abs(z[i,j])-abs(r[i,j]))/pk,
                           complex_pct=100*abs(z[i,j]-r[i,j])/pk,miss=abs(delta[j])>3,
                           disputed=(abs(delta[j])>3)!=(abs(other[j])>3))
def grouped(rows,keys):
    g={}
    for x in rows:g.setdefault(tuple(x[k] for k in keys),[]).append(x)
    return list(g.values())
def summary(rows,limits):
    for limit in limits:
        a=[x for x in rows if x['depth']<=limit]
        if not a:continue
        w=max(a,key=lambda x:abs(x['db']))
        yield dict(method=w['method'],pol=w['pol'],limit=limit if limit<1000 else 'all',unit=w['unit'],density=w['density'],
                   pairs=len(set((x['case'],x['GHz']) for x in a)),n=len(a),
                   matched=len(set((x['case'],x['GHz']) for x in a if x['equal'])),
                   bad_pairs=len(set((x['case'],x['GHz']) for x in a if x['miss'])),
                   misses=sum(x['miss'] for x in a),disputed=sum(x['disputed'] for x in a),worst_case=w['case'],GHz=w['GHz'],
                   worst_angle=w['angle'],depth=w['depth'],observed=w['observed'],reference=w['reference'],db=w['db'],
                   boundary_db=w['boundary_db'],mag_pct=w['magnitude_pct'],complex_pct=w['complex_pct'],
                   max_complex_pct=max(x['complex_pct'] for x in a))
def analyze():
    values=[];extra=[]
    for folder,dest in [('data',values),('checks',extra)]:
        for path in sorted((root/folder).glob("*json")):
            if path.stem.endswith("_fixed") and path.with_name(path.name.replace("_fixed.json","_screen.json")).exists():continue
            m=json.loads(path.read_text())
            if m['status']!='ok':print('Incomplete',path.name,m.get('reason'))
            dest.extend(record(path))
    save('angles.csv',values)
    groups=grouped(values,['method','pol'])
    allrows=[a for rows in groups for a in summary(rows,[20,30,40,60,1000])]
    save('summary.csv',allrows)
    save('frequencies.csv',[a for g in grouped(values,['method','pol','case','GHz']) for a in summary(g,[20,30,1000])])
    save('controls.csv',[a for g in grouped(extra,['method','pol','case','GHz','unit','density']) for a in summary(g,[1000])])
    for row in allrows:
        if row['limit'] not in ('all',30):continue
        print('{method:7s} {pol} {limit:3} matched {matched}/{pairs} bad {bad_pairs} misses {misses}/{n} disputed {disputed} worst {worst_case} {GHz:g} {worst_angle:g} deg {db:+.5f} dB at {depth:.3f} down, {mag_pct:.4g}% peak'.format(**row))
    for x in extra:
        if x['disputed']:print('Ambiguous',x)
if __name__=='__main__':analyze()
