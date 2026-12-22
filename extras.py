"""Scale, component separation and adverse cases. Additional repeated block is separate."""
from panel import solve,ref,audit,sys,os
extra=['freshstrips','freshmagnet','freshbacked','freshlip']
def transfer(i):
    if len(os.sched_getaffinity(0))>1:os.sched_setaffinity(0,{i})
    key=extra[i]
    # Four adjacent arms, alternate the order. Compare within each quartet.
    for arm in ('stock','radial','joint','stream'):solve(key,'compressed',arm,'compressed'+arm)
    ref(key,'ref')
    for j in range(3):
        arms=['stock','stream','radial','joint']
        if (i+j)%2:arms.reverse()
        for arm in arms:solve(key,'compressed',arm,'timecompressed'+arm+str(j))
def control(i):
    if len(os.sched_getaffinity(0))>1:os.sched_setaffinity(0,{i})
    for key in [['cyl192','cyl384','cyl768','extreme'],['ecc','loss','stack','contrast100'],['offsetP2','finP3'],['skew1500']][i]:
        if key=='skew1500':
            for arm in ('stock','joint'):solve(key,'compressed',arm,'compressed'+arm)
            ref(key,'ref')
        else:audit(key)
def four():
    for key in ['notch','magnet','insert','loose']:
        for arm in ('stock','joint'):solve(key,'compressed',arm,'wide'+arm,4)
        ref(key,'ref4')
if __name__=='__main__':
    if sys.argv[1]=='four':four()
    else:{'control':control,'transfer':transfer}[sys.argv[1]](int(sys.argv[2]))
