"""Compare lower-bound refusal and upper-bound strip rollback, including non-AVX dispatch."""
from farbench import select,inputs,digest,orig
from types import SimpleNamespace
from pathlib import Path
import numpy as np
import json,subprocess
for a in ('rebuilt','single'):
    subprocess.run(['gcc','-O3','-std=c99','-ffp-contract=off','-DGHOST_NO_AVX',
        '-fPIC','-shared','generated/'+a+'.c','-lm','-o','generated/scalar_'+a+'.so'],check=True)
def pick(a):
    if not a.startswith('scalar'):return select(a)
    f=select('shipped')
    p=Path('generated',a+'.so').resolve()
    f.library_path=lambda key:p if key=='far' else orig(key)
    assert f.library()
    return f
counts={}
for q in (5,6,7,8):
    for k in (6.,12.-.35j):
        for n in (1,9,25):
            for late in (1,q//2,q-1):
                for mode in ('upper','lower','whole'):
                    args,kw=inputs(771+n,n,q,2,k,'s',light=True)
                    T,_,obs,src=args[:4]
                    ix=int(np.searchsorted(T.bounds,160/abs(k)))
                    assert 0<ix<len(T.bounds)-1 and T.normalized_power.shape[1]==13
                    x=T.bounds[ix]
                    args[8][0,0]=True
                    obs[0,:,:]=0.
                    src[0,:,0]=x
                    src[0,:,1]=0.
                    sign=1 if mode=='lower' else -1
                    obs[0,:late,0]=-sign*.01
                    obs[0,late:,0]=sign*.01
                    if mode=='lower':
                        # Isolate the pair that leaves the covered range late in the quadrature.
                        args[8][:]=False
                        args[8][0,0]=True
                    lo,hi=(ix,len(T.bounds)-1) if mode=='lower' else (0,ix if mode=='upper' else len(T.bounds)-1)
                    t=SimpleNamespace(bounds=T.bounds[lo:hi+1].copy(),normalized_power=T.normalized_power[lo:hi].copy(),native_checked=True)
                    for cpu,aa in [('dispatch',('shipped','rebuilt','single')),('scalar',('scalar_rebuilt','scalar_single'))]:
                        digests=[digest(pick(a).far_block(t,*args[1:],**kw))for a in aa]
                        assert len(set(digests))==1 and (digests[0]=='none')==(mode=='lower'),(cpu,q,k,n,late,mode,digests)
                        key=cpu+'_'+mode
                        counts[key]=counts.get(key,0)+1
print(counts)
Path('q/results/partial.json').write_text(json.dumps(counts,indent=2)+'\n')
