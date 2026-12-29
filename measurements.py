from reference import *
import sys
for name in sys.argv[1:] or cases:
    for te in [0,1]:
        last=None
        for h in [.006,.003,.0015]:
            out=fem(name,te,h)
            np.save(f'volume/{name}-{te}-{h}.npy',out)
            print(name,te,h,abs(out).max(),None if last is None else abs(out-last).max()/abs(out).max(),flush=True)
            last=out
