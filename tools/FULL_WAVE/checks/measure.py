"""Run one benchmark through the standalone API, including geometry preparation."""
import argparse
import json
from pathlib import Path
from time import perf_counter,process_time

import numpy as np

from .baseline import fixture
from .metrics import report, score
from fullwave import solve


def parse():
    p = argparse.ArgumentParser()
    p.add_argument('name')
    p.add_argument('ghz', type=float)
    p.add_argument('--options', type=json.loads, default={})
    p.add_argument('--model', type=json.loads, default={}, help='JSON with blocks and materials')
    p.add_argument('--save', help='Save fields in flattened fixture order as .npy')
    p.add_argument('--compare', type=Path, help='Other flattened fixture fields')
    p.add_argument('--grid',type=Path,help='Also archive the full public result for review')
    p.add_argument('--plan',action='store_true')
    return p.parse_args()


def main():
    args = parse()
    t, az, el, truth = fixture(args.name,args.ghz)
    comparison = 'series' if args.name=='ball' else 'GHOST'
    if args.model:
        truth = None
    if args.compare:
        comparison = str(args.compare)
        truth = np.load(args.compare)[:, :2]
    elif truth is None:
        comparison = 'unscored'
    a, ia = np.unique(az,return_inverse=True)
    e, ie = np.unique(el,return_inverse=True)
    data = dict(name=args.name,ghz=args.ghz,options=args.options,model=args.model,
                comparison=comparison,save=args.save)
    tic,started = perf_counter(),process_time()
    try:
        result = solve(t,[args.ghz],a,e,options=args.options,plan=args.plan,**args.model)
    except ValueError as exc:
        report('refused',tic,**data,reason=str(exc),process_s=process_time()-started)
        return
    if args.plan:
        report('plan',tic,**data,plans=result,process_s=process_time()-started)
        return
    field = result.field[ia.ravel(),ie.ravel(),0,:]
    detail = result.diagnostics[0]
    if truth is None:
        scores = {}
    else:
        scores = score(field[:, :2],truth)
        if 'index' in scores:
            row, channel = divmod(scores['index'],2)
            scores.update(worst_az=float(az[row]), worst_el=float(el[row]),
                          channel=['VV','HH'][channel])
    if args.grid:
        data['grid'] = str(args.grid)
    report('production',tic,**data,details=detail,**scores,process_s=process_time()-started)
    if args.save:
        np.save(args.save,field)
    if args.grid:
        result.save(args.grid)


if __name__=='__main__':
    main()
