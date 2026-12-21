"""Fresh child processes for every fit. Run timed trials serially, correctness work in small groups."""
from concurrent.futures import ThreadPoolExecutor
from grid import group
import sys
tests=dict(
    grainlow='384,240,grain,0.93,0,1,1,auto',
    offset='420,300,oval,1.27,0,1,1,auto',
    lossy2='500,220,lossy,0.81,7,1,1,auto',
    petal2='340,175,petal,1.16,2,2,1,auto',
    big='1200,400,grain,1.13,0,1,1,auto',
    s1='260,400,grain,1.13,1,1,1,auto',
    s3='260,400,grain,1.13,3,1,1,auto',
    q400='260,400,grain,1.13,0,1,1,auto',
    q100='260,100,grain,1.13,0,1,1,auto',
    tiny='260,12,grain,1.13,0,1,1,auto',
    rhs='260,400,grain,1.13,0,1,1,off',
    s7='260,400,grain,1.13,7,1,1,auto',
    s33='260,400,grain,1.13,33,1,1,auto',
    petal='300,200,petal,1.06,0,1,1,auto',
    tilt='320,400,oval,0.96,0,1,1,auto',
    warm='320,160,lossy,1.12,0,1,1,auto',
    dual='260,400,dual,1.13,0,1,1,auto',
    degree2='200,200,grain,1.13,0,2,1,auto',
    multi='260,400,grain,1.13,0,1,4,auto',
    fine='576,400,grain,1.13,0,1,1,auto',
    c256='256,400,circle,1,0,1,1,auto',
    c512='512,400,circle,1,0,1,1,auto',
    c768='768,400,circle,1,0,1,1,auto')
if __name__=='__main__':
    cases=sys.argv[2].split()
    arms=sys.argv[3].split()
    if sys.argv[1]=='audit':
        with ThreadPoolExecutor(int(sys.argv[4])) as pool:
            list(pool.map(lambda k:group(k,tests[k],' '.join(arms)),cases))
    else:
        for trial in range(1,int(sys.argv[4])+1):
            for k in cases:
                group(k,tests[k],' '.join(arms if trial%2 else arms[::-1]),'timed',str(trial))
