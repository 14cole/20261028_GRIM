"""Challenge the polygon approximation with additional interpolation nodes."""
import json
import numpy as np
from cases import CASES,LOOKS_DEG
from panels import Mesh
from measure import errors,references


def ghost():
    result={}
    for row in map(json.loads, open('ghost.jsonl')):
        if 'refused' in row:
            print('refusal',row)
            continue
        if row['units']=='meters':
            for pol in ('HH','VV'):
                result[row['case'],row['n'],pol]=np.array(row[pol]['B']) @ [1.,1j]
    for pol in ('HH','VV'):
        if ('film',16,pol) in result and ('air',16,pol) in result:
            result['change',16,pol]=result['film',16,pol]-result['air',16,pol]
    return result


if __name__=='__main__':
    refs = references()
    solved = ghost()
    for n in [16,32,64,128]:
        for p in [6,8,10]:
            vals = {}
            g = Mesh(n,p,8*p+12,False)
            for case in (['dip','film','air','magnetic'] if n==16 else ['dip']):
                vals[case]=g.fields(*CASES[case],LOOKS_DEG)
            if 'film' in vals:
                vals['change']={pol:vals['film'][pol]-vals['air'][pol] for pol in ('HH','VV')}
            for case in ('dip','change','magnetic'):
                if case not in vals:continue
                for pol,v in vals[case].items():
                    solver=solved.get((case,n,pol))
                    row=dict(n=n,p=p,case=case,pol=pol,B=np.stack((v.real,v.imag),axis=1).tolist(),
                             model=errors(v,refs[case][pol]))
                    if solver is not None:
                        row.update(ghost_db=float(max(abs(20*np.log10(abs(solver/v))))),
                                   ghost_peak_pct=float(100*max(abs(solver-v))/max(abs(v))),
                                   ghost=errors(solver,refs[case][pol]))
                    print(json.dumps(row),flush=True)
