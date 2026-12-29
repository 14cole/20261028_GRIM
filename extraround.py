from metrics import *
for d in [0,.01]:
    for n in [0,-80]:
        run(f'check{n}_{d}',body('flat',d,n),bor,angles,workers=1)
        if d: continue
        r=run(f'checkshift{n}',body('flat',.01,n,.1),bor,angles,workers=1)
        if r:
            for p in ('VV','HH'):
                f=field(read(f'flat_0.01_{n}')['result'],p)
                print('translate',n,p,abs(field(r,p)-f*exp(.2j*k*cos(np.deg2rad(angles)))).max()/abs(f).max())
