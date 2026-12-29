"""Reproduce the weak sphere result with one certified GHOST run.
Use --saved to check the stored amplitudes in seconds without importing GHOST.
"""
import argparse
from math import pi
from cases import A,C0,DB_LIMIT,MAX_REF_CHANGE_DB,MAX_REF_RESIDUAL,SPHERES,mie
from report import errors,records


def compare(got):
    x,eps,mu,_,_ = SPHERES['dip']
    smooth = A*mie(x,eps,mu)
    shape = records('shape.jsonl')
    last = [r for r in shape if r.get('shape')==12][-1]
    assert abs(last['step_dB']) < MAX_REF_CHANGE_DB
    assert last['resid'] < MAX_REF_RESIDUAL
    drawn = A*complex(last['real'],last['imag'])
    print(f"50 mm radius, {x*C0/(2*pi*A)*1e-9:.11f} GHz, relative permittivity {eps}.")
    print(f"Certified with {got['elements'][0]} elements. Axial VV and HH.")
    for label,ref in [('Smooth Mie',smooth),('12-chord MFS',drawn)]:
        worst,delta,pct,pol,angle,level=max(errors(got,ref))
        print(f"{label}: GHOST {level:.6f}, reference {level-delta:.6f} dBsm, "
              f"difference {delta:+.6f} dB. Complex error {pct:.5f}% of sampled peak.")
        assert (worst>DB_LIMIT)==(label=='Smooth Mie')


if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--saved',action='store_true')
    if p.parse_args().saved:
        got=records('dip.jsonl')[0]
    else:
        from run import run
        got=run('dip')
    compare(got)
