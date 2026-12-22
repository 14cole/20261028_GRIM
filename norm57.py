"""One reconstruction for the two norm traversals. Private research implementation."""
from ghost_backend.compressed import hmatrix as h
import numpy as np
import time,contextlib
stats=[]
original=h.HMatrixOperator._norms
absolute=h.HMatrixOperator._absolute

def fused(self,row_scale=None,dimensionless=False,include_dimensionless=False):
    """Used only by _norms. Its caller ignores the physical column maximum."""
    assert row_scale is None and not dimensionless
    n=self.n
    a0=time.perf_counter()
    groups=sum(len(row.columns) for row in self.near+self.dense_far+self.far)
    log=dict(n=n,columns=groups,skipped=0,missed=0,used=0)
    stats.append(log)
    charged=0 if getattr(self.oracle,'kind',None)=='sheet_dielectric' else h.SHEET_SCALING_BYTES_PER_DOF*n
    # Keep spooled arrays lazy and decline marginal budget. No change to admission rules.
    if (not any(r.rank for r in self.far) or self.ledger.bytes+charged>self.budget or
        any(not isinstance(r.u,np.ndarray) for r in self.near+self.far+self.dense_far)):
        log.update(skipped=1)
        return absolute(self,include_dimensionless=include_dimensionless)
    # Additional column partials, provisional scales and scratch copies. Fail closed.
    from ghost_backend.compressed.operator import _thread_budget
    add=8*(groups+6*n)+2*1024**2*min(8,_thread_budget())
    with h._cross_allocation(add):
        provisional=np.ones(n)
        rows_sum=np.zeros(n)
        rows_max=np.zeros(n)
        chunks={}
        def visit(row):
            a,b=row.start,row.stop
            width=max(1,(4*1024**2)//max(1,16*(b-a)))
            local_sum,local_max=np.zeros(b-a),np.zeros(b-a)
            col_sum,eq_max,eq_sum=(np.zeros(len(row.columns)) for _ in range(3))
            scaled_sum=np.zeros(b-a) if include_dimensionless else None
            scaled_columns=np.zeros(len(row.columns)) if include_dimensionless else None
            u=row.u[:]
            v=None if row.v is None else row.v[:]
            if row.kind==0:
                # One dense near row per disjoint leaf. Do the near reduction first.
                for c in range(0,len(row.columns),width):
                    np.maximum(local_max,abs(u[:,c:c+width]).max(axis=1),out=local_max)
                provisional[a:b]=np.where(local_max>0,local_max,1.)
            for c in range(0,len(row.columns),width):
                sl=slice(c,c+width)
                value=abs(u[:,sl] if v is None else u@v[:,sl])
                local_sum+=value.sum(axis=1)
                if row.kind!=0:np.maximum(local_max,value.max(axis=1),out=local_max)
                col_sum[sl]=value.sum(axis=0)
                if include_dimensionless:
                    scaled=value.copy(order='K')
                    scaled*=self.compression_rows[a:b,None]
                    scaled*=self.compression_columns[None,row.columns[sl]]
                    scaled_sum+=scaled.sum(axis=1)
                    scaled_columns[sl]=scaled.sum(axis=0)
                    del scaled
                value/=provisional[a:b,None]
                eq_sum[sl]=value.sum(axis=0)
                eq_max[sl]=value.max(axis=0)
            chunks[row.kind,row.row]=(row,local_sum,local_max,col_sum,eq_max,eq_sum,scaled_sum,scaled_columns)
        with self.product_scope():
            # A full check is needed for irregular synthetic layouts.
            for key in sorted(self.groups,key=lambda k:(k[1]!=0,k)):
                self._map(visit,self.groups[key])
        cols=np.zeros(n)
        total,peak=np.zeros(n),np.zeros(n)
        if include_dimensionless: drows,dcols=np.zeros(n),np.zeros(n)
        for key in sorted(chunks):
            row,rs,rm,cs,em,es,ds,dc=chunks.pop(key)
            a,b=row.start,row.stop
            rows_sum[a:b]+=rs
            np.maximum(rows_max[a:b],rm,out=rows_max[a:b])
            np.add.at(cols,row.columns,cs)
            np.add.at(total,row.columns,es)
            np.maximum.at(peak,row.columns,em)
            if include_dimensionless:
                drows[a:b]+=ds
                np.add.at(dcols,row.columns,dc)
        wrong=int(np.count_nonzero(provisional!=np.where(rows_max>0,rows_max,1.)))
        log.update(missed=wrong,seconds=time.perf_counter()-a0)
        if not wrong and np.all(np.isfinite(peak)) and np.all(np.isfinite(total)):
            r,c,t=(np.empty(n) for _ in range(3))
            r[self.order]=provisional
            c[self.order]=np.where(peak>0,peak,1.)
            t[self.order]=total
            if charged:self._reserve(charged)
            self._sheet_scaling=(r,c,float(np.max(t/c)))
            log.update(used=1)
    out=(rows_sum,rows_max,cols,None)
    return out+(drows,dcols) if include_dimensionless else out

def install(check=False):
    import inspect,textwrap
    cls=h.HMatrixOperator
    assert cls._norms is original
    src=textwrap.dedent(inspect.getsource(original))
    assert src.count('self._absolute(')==1
    scope=dict(vars(h),_fused=fused)
    exec(compile(src.replace('self._absolute(','_fused(self,'),'<one reconstruction>','exec'),scope)
    apply=scope['_norms']
    def run(self):
        self._sheet_scaling=None
        apply(self)
        if check:
            new=self.equilibrate()
            keys=('row_norm','row_max','column_norm','dimensionless_norms','row_error','column_error')
            save={k:getattr(self,k) for k in keys}
            self._sheet_scaling=None
            original(self)
            for k in keys:np.testing.assert_array_equal(save[k],getattr(self,k))
            for x,y in zip(new,self.equilibrate()):np.testing.assert_array_equal(x,y)
            self._sheet_scaling=new
    cls._norms=run
