"""Third independent resolution and repeat the first break in inches and with N=-40."""
from run import CASES, solve
from cases import reference
from reference import ANGLES
import numpy as np, sys,json
for index in map(int,sys.argv[1:]):
    case=CASES[index]
    print(json.dumps(case))
    old=np.load('out/%03d.npz'%index)
    third=reference(case,2)
    hit=np.argwhere((abs(20*np.log10(old['ghost']/abs(old['hi'])))>3)&
                    (abs(old['lo']-old['hi'])<=.005*abs(old['hi'])))
    if case['family']=='disk':hit=np.array([pair for pair in hit if tuple(pair)!=(0,180)])
    rows=[('meters',case['n'],old['ghost'])]
    for units,n in [('inches',case['n']),('meters',-40)]:
        y=solve(case,units=units,n=n)
        rows.append((units,n,y['ghost']))
    for r,j in hit:
        expected=abs(third[r,j])
        peak=max(abs(third[r]))
        dbs=20*np.log10(abs(np.array([old['lo'][r,j],old['hi'][r,j],third[r,j]])))
        print(('VV','HH')[r],ANGLES[j],'reference dB',dbs,'depth dB',20*np.log10(peak/expected))
        assert abs(dbs[-1]-dbs[-2])<.1
        for units,n,g in rows:
            print(units,n,'dB',20*np.log10(g[r,j]),'error dB',20*np.log10(g[r,j]/expected),
                  'percent peak',100*abs(g[r,j]-expected)/peak)
