"""Reproduce the native fixed-field path and capture the precise first refusal."""
import argparse, json, os, resource, sys, time, traceback
from pathlib import Path
import numpy as np
p=argparse.ArgumentParser();p.add_argument('method',choices=['stock','local','relative','compensated']);p.add_argument('ppw',type=int);p.add_argument('depth',type=int);p.add_argument('out',type=Path);args=p.parse_args()
here=Path(__file__).resolve().parent
repo=Path(os.environ['GRIM_ROOT']).resolve();survey=Path(os.environ['SURVEY']).resolve()
sys.path[:0]=[str(repo/'tools/GHOST'),str(survey),str(survey.parents[1]/'claude-2026-11-29/discretization-study')]
from ghost_backend.twod.assembly import thin_gap
import multi,bodies,methods
from stable import install
if args.method!='stock':install(thin_gap,args.method)
ch,media=bodies.held(); text=multi.geo(ch,media,fixed=(1/args.ppw,args.depth),ghz=3.)
args.out.parent.mkdir(parents=True,exist_ok=True)
args.out.with_suffix('.geo').write_text(text)
rec=dict(method=args.method,ppw=args.ppw,depth=args.depth,affinity=sorted(os.sched_getaffinity(0)))
start=time.perf_counter()
try:
    angles=np.arange(0.,360.,2.)
    r=methods.ghost(text,3.,angles,threads=1,basis_order=3,factorization='dense')
    np.savez_compressed(args.out.with_suffix('.npz'),TE=r['TE'],TM=r['TM'],angles=angles)
    rec.update(status='passed',metadata=r['info'])
except FloatingPointError as e:
    rec.update(status='refused',error=str(e))
    for frame,lineno in traceback.walk_tb(e.__traceback__):
        if frame.f_code.co_name=='thin_gap_moments':
            d=frame.f_locals
            outer={key:d[key] for key in ['op0','op1','sp0','sp1','on','sn','k','obs_normal_deriv','want_s','want_k','degree','rtol','max_depth']}
        if frame.f_code.co_name=='integrate':
            d=frame.f_locals;i=int(d['i']);idx=int(d['pair'][i]);err=d['error']
            rec['failing']=dict(pair=int(idx),depth=d['depth'],a=d['a'][i],b=d['b'][i],parts=d['parts'],estimated=err[i],maximum=err.max(),interval_count=len(err),active=int(np.count_nonzero(err>d['rtol'])))
            arrays={k:np.array(outer[k][idx:idx+1]) for k in ('op0','op1','sp0','sp1','on','sn')}
            arrays.update({k:np.array(outer[k]) for k in ('k','obs_normal_deriv','want_s','want_k','degree','rtol','max_depth')})
            for chan,key in enumerate(('S','K')):
                old=d['coarse'][chan][i];new=d['fine'][chan][i];children=d['whole'][chan][i]
                diff=np.linalg.norm(old-new)
                scale=np.linalg.norm(children[0])+np.linalg.norm(children[1])
                rec['failing'][key]=dict(change=float(diff),child_norm_sum=float(scale),absolute_floor=float(d['floor'][idx]),ratio=float(diff/max(scale,d['floor'][idx])))
            np.savez(args.out.with_name(args.out.name+'-pair').with_suffix('.npz'),**arrays)
rec.update(s=time.perf_counter()-start,rss_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024)
args.out.with_suffix('.json').write_text(json.dumps(rec,indent=2,default=lambda x:x.item())+'\n')
print(args.out,rec['status'],rec['s'],rec.get('failing'),flush=True)
