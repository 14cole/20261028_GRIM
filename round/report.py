"""Compute the largest local dB error and complex error as percent of the
reference peak over the sampled aspects. Angles and channels with the
same analytic reference are grouped. A single axial observation has
no dynamic range within the sample."""
import json
import sys
import numpy as np
from cases import A,SPHERES,mie,DB_LIMIT
from check import db

def records(path):
    with open(path) as fh:
        return [json.loads(s) for s in fh]

def errors(record,ref,factor=1.):
    for pol in ('VV','HH'):
        for angle,re,im in record[pol]:
            got=complex(re,im)*factor
            yield (abs(db(got/ref)),db(got/ref),100*abs(got-ref)/abs(ref),
                   pol,angle,10*np.log10(4*np.pi*abs(got)**2))

def report(paths):
    refs={v['name']:A*complex(v['real'],v['imag']) for v in records('refs.jsonl')
          if v.get('accepted',False)}
    from pathlib import Path
    if Path("refine.jsonl").exists():
        refs.update({v['name']:A*complex(v['real'],v['imag']) for v in records('refine.jsonl')
                     if v.get('accepted',False)})
    refs.update({name:A*mie(*p[:-1]) for name,p in SPHERES.items()})
    print('Case,units,N,chords,status,pol,angle,got_dBsm,ref_dBsm,error_dB,complex_error_pct_at_angle,max_complex_error_pct')
    for path in paths:
        for rec in records(path):
            name=rec['name']
            chords=rec['facets'] or (SPHERES[name][-1] if name in SPHERES else 0)
            tag=f"{name},{rec['units']},{rec['n']},{chords}"
            if rec.get('volume'):
                tag=tag.replace(name+',',name+'-volume,',1)
            if 'error' in rec or name not in refs:
                print(tag+',refused' if 'error' in rec else tag+',reference_unresolved')
                continue
            ref=refs[name]
            # Apply the preregistered half-RCS fault to an exact input.
            exact={s:[[0.,ref.real,ref.imag]] for s in ('VV','HH')}
            assert max(errors(exact,ref,1/np.sqrt(2)))[0]>DB_LIMIT
            rows=list(errors(rec,ref))
            worst,delta,pct,pol,angle,got=max(rows)
            max_pct=max(r[2] for r in rows)
            status='flag' if worst>DB_LIMIT else 'pass'
            print(f'{tag},{status},{pol},{angle:g},{got:.7f},{got-delta:.7f},{delta:.7f},{pct:.7f},{max_pct:.7f}')

if __name__=='__main__':
    report(sys.argv[1:] or ['results.jsonl','dip.jsonl'])
