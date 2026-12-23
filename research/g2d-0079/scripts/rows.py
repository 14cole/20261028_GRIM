"""rows.py SPEC OUT: operator error on random exact rows of a system too large for dense LU, where FFT translations switch on."""
import sys,json
spec_path,out=sys.argv[1:3];sys.argv=['x',spec_path,'x']
import dissect,solve,backend,numpy as np
from toeplitz import Toeplitz,Row
spec=json.load(open(spec_path));rng=np.random.default_rng(20261223);doc=dict(name=spec['name'],channels={})
with solve.execution_scope(dict(solve.options('fmm',1,9.,1),rhs_compression='off'),limit_blas=True):
    for pol in('TE','TM'):
        f=dissect.capture(solve.build(spec),spec['ghz'],pol,1);o=f['oracle'];n=o.n
        op=backend.FMMOperator(o,f['xy'],f['radius'],dict(backend.PROFILES['compact']),[],2)
        parts=[p for t in op.m2l for p in (t[3].parts if isinstance(t[3],Row) else [t[3]])];moves=[p for t in op.up+op.down for p in (t[3].parts if hasattr(t[3],'parts') else [t[3]]) if isinstance(p,Toeplitz)]
        ids=np.sort(rng.choice(n,160,replace=False));E=np.concatenate([o.get(ids,np.arange(s,min(n,s+4096))) for s in range(0,n,4096)],axis=1)
        U=np.zeros((n,len(ids)),complex);U[ids,np.arange(len(ids))]=1;back=op.adjoint(U).conj().T
        X=np.exp(2j*np.pi*rng.random((n,8)));Y=(op@X)[ids];T=E@X;size=abs(E).sum(1)
        doc['channels'][pol]=dict(n=n,translations=len(parts),fft_translations=sum(p.spectral for p in parts),fft_shifts=sum(bool(p.spectral) for p in moves),max_modes=max(max(p.shape) for p in parts),ranks=op.ranks(),
            row_error_plain=float(abs(back-E).sum(1).max()/size.max()),row_error_own_scale=float((abs(back-E).sum(1)/size).max()),product_error_plain=float(abs(Y-T).max()/size.max()),product_error_own_scale=float((abs(Y-T).max(1)/size).max()),finite=bool(np.isfinite(back).all() and np.isfinite(Y).all()))
        del op
json.dump(doc,open(out+'.json','w'));print(json.dumps(doc))
