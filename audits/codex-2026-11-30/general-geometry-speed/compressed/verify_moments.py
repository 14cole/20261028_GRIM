"""Compare deterministic row independence and changes under the alternative fixed row width."""
import json,sys
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(sys.argv[1]).resolve()/'tools/GHOST'))
from ghost_backend.twod import polynomial_quadrature as q
rng=np.random.default_rng(20261130)
results=[]
for order in [8,14,30]:
    for singular in [False,True]:
        bx,by,_=q._nodes(order,singular)
        for count in [1,7,8,9,64,65]:
            kernels=rng.normal(size=(2,count,len(bx)))+1j*rng.normal(size=(2,count,len(bx)))
            offsets=rng.uniform(0,0.5,(2,count))
            scales=1-offsets
            arg=(bx,by,offsets[0],scales[0],offsets[1],scales[1])
            q._MOMENT_GEMM_ROWS=64
            standard=q._monomial_moments(kernels,*arg)
            q._MOMENT_GEMM_ROWS=8
            trial=q._monomial_moments(kernels,*arg)
            sample=count-1
            single=q._monomial_moments(kernels[:,sample:sample+1],bx,by,*[a[sample:sample+1] for a in arg[2:]])
            reordered=np.arange(count)[::-1]
            flipped=q._monomial_moments(kernels[:,reordered],bx,by,*[a[reordered] for a in arg[2:]])[::-1]
            independent=bool(np.array_equal(trial[sample:sample+1],single) and np.array_equal(trial,flipped))
            ratio=float(np.max(abs(trial-standard))/np.max(abs(standard)))
            assert independent and ratio<2e-13
            results.append(dict(order=order,singular=singular,count=count,independent=independent,
                normalized_difference=ratio))
Path('results/moment-check.json').write_text(json.dumps(results,indent=2)+'\n')
print(len(results),max(a['normalized_difference'] for a in results))
