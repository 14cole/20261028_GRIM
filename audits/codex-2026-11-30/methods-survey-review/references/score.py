"""Recompute every 15 GHz complex-field error on the independent references."""
import argparse
import json
from pathlib import Path

import numpy as np

ROOT=Path(__file__).resolve().parent

def fields(path):
    with np.load(path) as z:
        if 'angles' in z:
            np.testing.assert_array_equal(z['angles'],np.arange(0.,360.,2.))
        out={p:z[p] for p in ['TE','TM']}
    for x in out.values():
        assert x.shape==(180,) and np.all(np.isfinite(x))
    return out

def error(a,b):
    return {p:float(np.max(abs(a[p]-b[p]))/np.max(abs(b[p]))) for p in ['TE','TM']}

def main():
    p=argparse.ArgumentParser()
    p.add_argument('jobs',type=Path, help='Claude survey results/jobs')
    p.add_argument('--notch',required=True)
    p.add_argument('--twin',required=True)
    p.add_argument('--output',type=Path,default=ROOT/'rescore.json')
    a=p.parse_args(); results={}
    for case in ['notch','twin']:
        tag=getattr(a,case)
        reference=fields(ROOT/'results'/tag/'fields.npz')
        result={'reference':tag, 'refinements':{},'claude':{}}
        for f in sorted((ROOT/'results').glob(f'{case}-*/fields.npz')):
            result['refinements'][f.parent.name]=error(fields(f),reference)
        for f in sorted(a.jobs.glob(f'*_{case}_15_*.json')):
            meta=json.loads(f.read_text()); point={'published':meta['published']}
            if point['published']:
                point['error']=error(fields(f.with_suffix('.npz')),reference)
            else:
                point['refusal']=meta.get('refusal')
            result['claude'][f.stem]=point
        last=None
        result['nystrom_refinement_pairs']={}
        for level in ['6_6','8_8','8_12','12_16','16_20']:
            sol=fields(a.jobs/f'nystrom_{case}_15_{level}.npz')
            if last is not None:
                change=error(last[1],sol)
                fine_error=error(sol,reference)
                result['nystrom_refinement_pairs'][last[0]+'->'+level]={
                    'change':change,'fine_error':fine_error,'fine_error_over_change':{k:fine_error[k]/change[k] for k in change}}
            last=(level,sol)
        results[case]=result
    a.output.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    main()
