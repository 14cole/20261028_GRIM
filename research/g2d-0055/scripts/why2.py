# where the sampled error sits: per polarization, near/far part, row block and column density for the oversampled circle
import sys,run,numpy as np
from ghost_backend.compressed import hmatrix as H
_v=H.HMatrixOperator._validate
def val(self):
    try:_v(self)
    except Exception as e:print('FAILED',e)
    c=np.arange(self.n);A=self._get_positions(self.sample_rows,c);E=abs(self.sample_values-A)
    cs,rs=self.compression_columns,self.compression_rows[self.sample_rows]
    print('kind',getattr(self.oracle,'kind',None),'n',self.n,'scaling',self.compression_scaling,'rows',np.unique(self.compression_rows).round(12)[:4],'cols',np.unique(cs)[:4],'cnorm',self.compression_norm,'norm',self.operator_norm,'scaled',self.scaled_sampled_row_error)
    S=E*cs*rs[:,None]/self.compression_norm;w=S.sum(1);i=np.argsort(-w)[:4]
    print(' worst rows',self.order[self.sample_rows[i]],w[i],'median',np.median(w),'tail',(self.sample_tail*cs.max()*rs/self.compression_norm).max())
    j=np.argsort(-S[i[0]])[:6];print(' worst columns',self.order[j],S[i[0]][j],'dist',np.linalg.norm(self.coordinates[self.order[j]]-self.coordinates[self.order[self.sample_rows[i[0]]]],axis=1))
    for lst,nm in((self.near,'near'),(self.far,'far'),(self.dense_far,'dfar')):
        tot=0
        for b in lst:
            if b.start<=self.sample_rows[i[0]]<b.stop:
                ids=np.concatenate([np.arange(x,y) for x,y in b.ranges]) if len(b.ranges) else [];tot+=S[i[0]][ids].sum();print('   ',nm,b.start,b.stop,len(ids),S[i[0]][ids].sum(),None if b.v is None else b.u.shape[1])
    sys.stdout.flush()
    if self.n>4000 and '--stop' in sys.argv:
        global seen;seen=globals().get('seen',0)+1
        if seen==4:sys.exit()
H.HMatrixOperator._validate=val
stop='--stop' in sys.argv
exec(open('phys.py').read())
