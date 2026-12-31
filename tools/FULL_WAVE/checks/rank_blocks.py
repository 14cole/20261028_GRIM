"""Numerical ranks of axial cuts of an actual combined-field impedance matrix."""
import argparse
import numpy as np
from scipy.linalg import svdvals
from time import perf_counter

from .metrics import report


def rank(a, ghz, axis, level, location, span):
    start = perf_counter()
    singular = svdvals(a, overwrite_a=True,check_finite=False)
    tail = np.sqrt(np.r_[np.cumsum(singular[::-1]**2)[::-1],0.])
    tail /= tail[0]
    data = {}
    for exponent in (3,4,5,6,7,8):
        r = int(np.count_nonzero(tail>10**-exponent))
        data[str(exponent)] = [r,float(tail[r])]
    report('rank',start,ghz=ghz,axis=int(axis),span_m=float(span),size=a.shape,level=level,
           first=location,ranks=data)


def main(ghz):
    with np.load(f'scratch/factor-{ghz:g}.npz') as data:
        z,points = data['z'],data['points']
    axis = int(np.ptp(points,axis=0).argmax())
    order = np.argsort(points[:,axis])
    for level in range(6):
        for i,block in enumerate(np.array_split(order,2**level)):
            if len(block)<500:
                continue
            left,right = np.array_split(block,2)
            rank(z[np.ix_(left,right)],ghz,axis,level,i,np.ptp(points[block,axis]))
    pieces = np.array_split(order,8)
    for i in (2,3,5,7):
        block = np.r_[pieces[0],pieces[i]]
        rank(z[np.ix_(pieces[0],pieces[i])],ghz,axis,-1,i,np.ptp(points[block,axis]))


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--ghz',type=float,default=3.)
    main(p.parse_args().ghz)
