from campaign import *
def task(k):
    if k.startswith('xfer'):
        audit('challenge',k,['stock','old','new'],kit='extra')
    elif k in ('extreme','stack','insert','shield'):
        audit('split',k,['old','acc','ram','new'])
    else:
        k,i=k.split('/')
        audit('seed'+i,k,['new'],rep=int(i))
many(task,'xfer_skew xfer_mag xfer_three xfer_weak xfer_p2 xfer_loss extreme stack insert shield extreme/1 extreme/2 cyl768/1 cyl768/2 stack/1 stack/2'.split(),int(sys.argv[1]))
