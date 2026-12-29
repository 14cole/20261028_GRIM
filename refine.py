from reference import *
# Put extra vertices in a geometric series at both free tips
# to separate FEM endpoint error from scattering-model error.
for name in ['sheet1','sheet2','sheet3','sheet4']:
    typ,law,a,b,p=cases[name][0]
    u=.06-.008*2.**np.arange(0,-9,-1)
    v=np.r_[-.06,-u[::-1],u,.06]
    cases[name]=[(typ,law,a,b,np.c_[v,np.zeros_like(v)])]
    last=np.load(f'volume/{name}-1-0.0015.npy')
    for h in [.003,.0015]:
        r=fem(name,1,h)
        np.save(f'volume/grading-{name}-{h}.npy',r)
        print(name,h,abs(last-r).max()/abs(r).max(),flush=True)
        last=r
