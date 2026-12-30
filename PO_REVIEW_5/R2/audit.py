"""Reassemble the small mixed system before elimination, with explicit constraints."""
from band import *
from scipy.sparse import bmat
from scipy.linalg import block_diag as blocks

model={}
result=solve('one',2,3,M=8,audit=model)
L,W=model['local'],model['drive']
data=model['blocks']
orders=sorted(data)
# Tests are conjugated modal functions, and opposite orders pair by reciprocity.
A,C,Q,V,P=[],[],[],[],[]
for m in orders:
    a,c,q,v,idx,p=data[m]
    A.append(a);C.append(c);Q.append(q);V.append(v)
    q0=np.zeros((len(a),len(W)),complex)
    q0[idx,-p.shape[1]:]=p
    P.append(q0)
Z=np.block([[blocks(*A),np.vstack(C)],[np.vstack(C[::-1]).T,L]])
T=bmat([[block_diag(Q,format='csr'),csr_matrix(np.vstack(P))],
        [None,eye(len(W),format='csr')]],format='csr')
left=T.conj().T
Y=left@(Z@T)
B=left@np.vstack([*V,W])
X=lu_solve(factor(Y)[0],B)
curr=T@X
edges=model['idx']
J=curr[-len(W):]
r=(J[abs(edges)-1]*np.sign(edges[:,None])).reshape(result['root'][-1].shape)
rx=np.vstack([*V[::-1],W])
amp=field(rx,curr)
relative=lambda a,b:np.linalg.norm(a-b)/np.linalg.norm(b)
da=relative(amp,result['amp'][-1])
dj=relative(r,result['root'][-1])
dz=abs(20*np.log10(abs(amp/result['amp'][-1]))).max()
print('uncondensed rows',len(Y),'field',da,'root',dj,'max dB',dz)
assert max(da,dj)<1.e-9 and dz<1.e-8
np.savez_compressed(HERE/'audit.npz',amp=amp,root=r,schur_amp=result['amp'][-1],schur_root=result['root'][-1],
       relative_field=da,relative_root=dj,max_dB=dz,rows=len(Y),residual=relative(Y@X,B))
