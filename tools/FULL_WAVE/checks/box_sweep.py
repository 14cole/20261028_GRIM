"""Finite-frequency challenge of the static mean correction."""
from argparse import ArgumentParser

import numpy as np

from .weak_boxes import problem,trial,pack,report,BODIES,C0
from .box_dynamic import CASES,ORDERS,response
from .krylov_report import ROOT,read,field,compare


SCALE = 1.e-6
SIZES = [18,29]
METHODS = ['tight','both']


def coefficients(row):
    a,b,p = np.asarray(row['first'],float),field(row,'second'),field(row,'phase')
    assert a.shape==b.shape==(168,4) and p.shape==(168,)
    return a,b,p


def reference(index,order=ORDERS[-1]):
    rows = read(ROOT/'box_dynamic.jsonl')
    r, = (v for v in rows if v['index']==index and v['n']==order)
    assert (r['kind'],r['kD'])==CASES[index]
    return response(*coefficients(r),SCALE)


def solve_one(index,n,method):
    name,size = CASES[index]
    y = reference(index)
    args = problem(name,SCALE,n)
    args['frequencies'] = [size*C0/(2.e9*np.pi*np.linalg.norm(BODIES[name][0]))]
    out,start,data = trial(args,method,SCALE)
    x = out.field.reshape(-1,4)
    s = compare(x,y,False)
    s.pop('misses')
    report('box_sweep',start,index=index,n=n,kind=name,kD=size,scale=SCALE,method=method,
           detail=out.diagnostics[0],values=pack(x),score=s,**data)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('index',type=int,choices=range(len(CASES)))
    p.add_argument('n',type=int)
    p.add_argument('mode',choices=['all','solver',*METHODS],nargs='?',default='all')
    args = p.parse_args()
    for method in METHODS if args.mode=='all' else [args.mode]:
        solve_one(args.index,args.n,method)
