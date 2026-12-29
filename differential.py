from reference import *
# On small contrasts, subtract the spurious empty-domain scattered wave
# on exactly the same grid. This removes P1 dispersion of the excitation.
for te in [0,1]:
    last=None
    for h in [.006,.003,.0015,.001]:
        media[3]=(2,1)
        total=fem('thin',te,h)
        media[3]=(1,1)
        empty=fem('thin',te,h)
        out=total-empty
        np.savez(f'volume/thin-sub-{te}-{h}.npz',total=total,empty=empty,out=out)
        print(te,h,abs(out).max(),None if last is None else abs(out-last).max()/abs(out).max(),flush=True)
        last=out
