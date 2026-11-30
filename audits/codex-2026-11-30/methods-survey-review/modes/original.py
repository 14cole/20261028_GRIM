"""Replay Claude's unmodified solver methods on the two independently selected shapes."""
import os, sys, time, json, resource
from pathlib import Path
import numpy as np
s=Path(os.environ.get('SURVEY','../claude/audits/claude-2026-11-30/methods-survey')).resolve()
sys.path[:0]=[str(s),str(s.parents[1]/'claude-2026-11-29/discretization-study/vendor')]
from nystrom_pec import Bodies, cc
name=sys.argv[1];order=int(sys.argv[2]);depth=int(sys.argv[3]);offset=float(sys.argv[4]) if len(sys.argv)>4 else 0.
d=np.arange(0.,360.,2.);t=time.perf_counter()
if name=='square':
 shape=.6*np.array([[0.,0.],[1.,0.],[1.,1.],[0.,1.]])
 f=cc.C0/2*np.sqrt(2)*40/.6/1e9
else:
 shape=.01*np.array([[0.,0.],[10.,0.],[10.,8.],[8.,8.],[8.,2.],[2.,2.],[2.,8.],[0.,8.]])
 f=4.85
b=Bodies([shape],f*(1+offset),order,depth,.5)
tm,_,_=b.solve('TM',d,'cfie');c=b.cond
te,e,_=b.solve('TE',d,'chief')
stem=Path('results')/f'{name}-original-q{order}-d{depth}-k{offset}'
np.savez_compressed(str(stem)+'.npz',TE=te,TM=tm,angles=d)
Path(str(stem)+'.json').write_text(json.dumps(dict(n=len(b.z),elapsed_s=time.perf_counter()-t,peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,extinction=float(e.max()),cond_TM=c,cond_TE_boundary=b.cond,ghz=f*(1+offset)),indent=2))
