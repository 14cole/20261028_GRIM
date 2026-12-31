"""Reconstruct the diagnostics from signed complex data and compare every row."""
import sys
import numpy as np
from analysis17 import P,results
from results import save
import validate_rows,sphere

def main(make):
    print('Independent physical kernel checks')
    print('Dyadic CPU s, wall s, peak MiB',validate_rows.audit(P/'row_tests.npz'))
    print('Analytic CPU s, wall s, peak MiB',sphere.audit(P/'sphere.npz'))
    res=results()
    for name,d in res.items():save(P,name,d,make)
    if make:
        from plots17 import draw
        draw(res)
    r=res['checks.csv']
    print('Worst field checks')
    print(r.max().to_string())
    levels=res['summary.csv']
    print(levels[['GHz','method','over3','W1_over3','gain','loss']].to_string(index=False))
    d=res['inside.csv'].pivot(index=['GHz','method'],columns='part',values='global_rms')
    print(d.to_string())
    a=res['transfer.csv']
    print(a[(a['columns']=='odd')&(a.method=='T8')].to_string(index=False))
    print('Replayed',len(res),'tables from three frequencies.')
if __name__=='__main__':
    assert sys.argv[1:] in ([],['generate'])
    main(len(sys.argv)>1)
