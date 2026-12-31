from disk import *
cases={'thick':(.18,[0]*4),'thin':(.02,[0]*4),'duct':(.6,[0]*6),
       'all':(.18,[100]*4),'half':(.18,[100,100,0,0]),'two':(.18,[100,100,650,650]),
       'one':(.02,[100,0,0,0]),'both':(.02,[100,0,0,100]),
       'react':(.18,[5+150j]*4),'opposite':(.18,[5-150j]*4),
       'hi':(.18,[2000]*4),'lo':(.18,[5]*4)}
def refs(name):
    th,z=cases[name]
    p=Path('data')/('ref_'+name+'.csv')
    if not p.exists():
        t=perf_counter()
        print(name,flush=True)
        a,b=[reference(th,z,i,name=='duct') for i in [1,2]]
        print(name,perf_counter()-t,np.max(abs(a-b)),flush=True)
        np.savetxt(p,np.c_[a,b],delimiter=',',header='GHOST_1x_dBsm,GHOST_2x_dBsm',fmt='%.10f')
    a,b=np.loadtxt(p,delimiter=',').T
    return b,abs(a-b)
if __name__=='__main__':
    for name in cases:
        try:refs(name)
        except Exception as e: print(name,e)
