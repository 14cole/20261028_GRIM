"""Recompute physically invariant splits, weight-only controls and admissible facet comparisons."""
from pathlib import Path
import csv
from audit import read,truth,db,dbsm,save
from weak import X,MU


def load(name):
    return list(csv.DictReader(Path(name+'.csv').open()))


def value(row):
    return complex(float(row['field_re']),float(row['field_im']))


def facet_ref(x,faces):
    lines=[row for row in load('offset' if x==X+.004 else 'project') if float(row['x'])==x]
    smooth=[row for row in lines if int(row['facets'])==0]
    assert len(smooth)>=2 and max(abs(float(row['vs_mie_dB'])) for row in smooth)<0.01
    fitted=[row for row in lines if int(row['facets'])==faces]
    if x==X and faces==28:
        fitted=load('extend')
    if len(fitted)<3:
        return None
    z=value(fitted[-1])
    r=float(fitted[-1]['residual'])
    if max(abs(db(value(a),value(b))) for a,b in zip(fitted[-2:],fitted[-3:-1]))>=.1 or r>=.03:
        return None
    return z,r,int(fitted[-1]['cutoff'])


def fields(rec):
    for pol in ('VV','HH'):
        if 'error' in rec:
            continue
        angle,re,im=rec[pol][0]
        assert angle==0.
        yield pol,complex(re,im)


def summarize(records):
    projections=[]
    partitions=[]
    for i,rec in enumerate(records,1):
        j=rec['job']
        if j['family']!='rank' or 'error' in rec or j.get('loss'):
            continue
        if j.get('split'):
            base={k:v for k,v in j.items() if k!='split'}
            k=next(idx for idx,r in enumerate(records) if r['job']==base)
            ref,_,_=truth(j)
            for (pol,z),(_,old) in zip(fields(rec),fields(records[k])):
                partitions.append(dict(before=k+1,after=i,pol=pol,x=j['x'],delta=j['delta'],
                                       change_dB=db(z,old),pct_smooth_peak=100*abs((z-old)/ref),
                                       pct_original=100*abs(z/old-1)))
        if j['x'] not in (2.,X,X+.004) or j['delta']!=0.:
            continue
        facets=28*j.get('facets',1)
        result=facet_ref(j['x'],facets)
        if not result:
            print('Unresolved projection, skip',i)
            continue
        ref,resid,cut=result
        for pol,z in fields(rec):
            projections.append(dict(index=i,pol=pol,facets=facets,cut=cut,residual=resid,
                                measured_dBsm=dbsm(z),facet_dBsm=dbsm(ref),local_error_dB=db(z,ref),
                                complex_pct_axial=100*abs(z/ref-1),magnitude_pct_axial=100*abs(abs(z/ref)-1)))
    return projections,partitions


if __name__=='__main__':
    import sys
    p,s=summarize(read())
    for row in p+s:
        if row['pol']=='VV':
            print(row)
    if '--save' in sys.argv:
        save('projections',p)
        save('partitions',s)
