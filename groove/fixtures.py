"""Quick numeric fixtures. Regenerate without importing GRIM using 'python fixtures.py --build'."""
import csv
from pathlib import Path
import numpy as np

PATH=Path(__file__).with_name('fields.csv')
KEYS=['case','pol','fill','angle','ref_re','ref_im']

def write(rows,target=PATH):
    with target.open('w') as fh:
        out=csv.DictWriter(fh,KEYS,lineterminator='\n',extrasaction='ignore')
        out.writeheader()
        out.writerows(rows)

def independent_rows():
    from independent import solve_case,HALF,INTEGER,EPS,LOOKS
    for label,half in [('nominal',HALF),('integer',INTEGER)]:
        for pol in ['HH','VV']:
            a,b=[solve_case(half,eps,pol,N=192,M=360000) for eps in (1.,EPS)]
            for name,vec in [('air',a),('fill',b),('fill-air',b-a)]:
                for ang,z in zip(LOOKS,vec):
                    yield dict(case=label,pol=pol,fill=name,angle=ang,ref_re=z.real,ref_im=z.imag)

def load(label,pol,fill):
    with PATH.open() as fh:
        rows=[r for r in csv.DictReader(fh)
              if (r['case'],r['pol'],r['fill'])==(label,pol,fill)]
    if not rows:
        raise KeyError((label,pol,fill))
    return np.array([int(r['angle']) for r in rows]),np.array([complex(float(r['ref_re']),float(r['ref_im'])) for r in rows])

def check(label,pol,fill,angles,samples):
    """Use only for a curved sector of exactly these dimensions and conventions."""
    theta,target=load(label,pol,fill)
    np.testing.assert_array_equal(angles,theta)
    assert np.shape(samples)==np.shape(target)
    assert np.isfinite(samples).all()
    assert np.max(abs(samples-target))<=.001*np.max(abs(target))
    assert np.max(abs(20*np.log10(abs(samples/target))))<=.1

if __name__=='__main__':
    import sys
    if '--build' in sys.argv:
        write(independent_rows())
    if '--extract' in sys.argv:
        with PATH.with_name('sector.csv').open() as fh:
            write(r for r in csv.DictReader(fh) if r['case'] in ('nominal','integer'))
    for label in ['nominal','integer']:
        for pol in ['HH','VV']:
            theta,b=load(label,pol,'fill')
            a=load(label,pol,'air')[1]
            check(label,pol,'fill-air',theta,b-a)
    print('Fixture differences OK.')
