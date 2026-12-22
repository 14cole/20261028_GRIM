# which equations the exact validation rows cover, stock or candidate; stops after the first operator
import sys,run,numpy as np
from ghost_backend.compressed import hmatrix as H
_s=H._sample
def sample(oracle,targets,count):
    _s(oracle,targets,count)
    for t in targets:
        o=t.order[t.sample_rows];nn=getattr(t.oracle,'nn',None);r=t.compression_rows
        print('n',t.n,'nn',nn,'rows',len(o),'first equation',int((o<nn).sum()),'second',int((o>=nn).sum()),'reference norm %.4g'%t.compression_norm,'tree leaves',int(np.diff(np.r_[t.tree.start[t.tree.left<0] if hasattr(t.tree,'left') else 0]).max()) if hasattr(t.tree,'left') else '',flush=True)
    sys.exit()
H._sample=sample
exec(open('phys.py').read())
