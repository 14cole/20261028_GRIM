"""Repeat with independent dense mesh around 10 GHz. Check downstream consequences."""
from t3_common import *
from t3_prototypes import paired,more
def anchored(lo,hi,l):
    # Common quarter-wave constant stack. Add actual rows and retain original requested endpoints.
    center=np.median([c.C0/(4*.0254*d*np.sqrt(complex(e)*m).real*1e9) for d,e,m in l])
    x=center+np.outer([1,-1],np.geomspace(1e-10,.002,161)).ravel()
    return ir.refine_stack_rows(np.unique(np.r_[lo,x,center,hi]).tolist(),L(l))
for tag,(lo,hi,(f,l,r,rc)) in more['mirror'].items():
    if not tag.startswith('5-'):continue
    D=np.load('out/t3_poles'+tag+'.npz')
    for a in (ir.refine_stack_rows([lo,hi],L(l)),anchored(lo,hi,l)):
        z=np.interp(D['f'],a.frequencies,a.impedance)
        g=(z-c.ETA0)/(z+c.ETA0)
        print('pole',tag,len(a.impedance),a.unresolved,a.after,np.max(abs(g-D['g'])),np.count_nonzero(abs(g-D['g'])>.01))
    if tag=='5-1.0':
        print('refine',ir.refine_stack_rows([lo,10.,hi],L(l)).note())
tag='0.24'
D=np.load('cases/t3_lorentz'+tag+'.npz')
t,u=D['t'],D['u']
data=sp.SParameters(D['f'],t*0,t)
g=np.load('cases/t3_use.npz')['g']
for b in [None,paired(0*t,t,0*t,u,.81,8)]:
    a=sp.extract(data,sp.SampleSetup(float(tag)*.0254,branch=b))
    table=c.MaterialTable(D['f'].tolist(),a.eps.tolist(),a.mu.tolist())
    stack=L([(0,z0,1)])+[c.LoadedLayer(.24*.81*.0254,False,0,table,None)]
    m=c.compute_metal_loss_db_many(D['f'].tolist(),0,stack,'te')
    db=20*np.log10(abs(g))
    i=np.argmax(abs(m-db))
    print('P5 use',b,D['f'][i],m[i],db[i],abs(m[i]-db[i]),a.notes)
D=np.load('cases/t3_kk_finer.npz')
a=md.check_causality(D['f'],D['e'])
print('finer',a.verdict,a.text())
