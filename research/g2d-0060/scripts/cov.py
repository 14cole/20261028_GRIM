# norm the far tolerance is scaled by, against the exact scaled norm over all rows after assembly
import sys,run,numpy as np
from ghost_backend.compressed import hmatrix as H
o=H._sample
def s(oracle,targets,c,**k):
    r=o(oracle,targets,c,**k)
    if not k.get('validation'):
        for t in targets:
            nn=getattr(t.oracle,'nn',None);p=t.order[t.sample_rows]
            print('n',t.n,'rows',len(p),'on first equation',None if nn is None else int((p<nn).sum()),'reference %.3g'%t.compression_norm,flush=True)
    else:
        for t in targets:
            v=t.sample_values;cs=t.compression_columns;rs=t.compression_rows[t.sample_rows];print('   norm over validation rows %.3g'%((abs(v)*cs).sum(1)*rs).max(),flush=True)
        sys.exit()
    return r
H._sample=s
run.call(sys.argv[1],float(sys.argv[2]),'automatic',4,float(sys.argv[3]))
