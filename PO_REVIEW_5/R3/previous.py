"""Repeat both Round 4 suites on the checked-out submission or prior trial."""
from fixtures import *
def replay():
    for label,t,f,el,az,batch,bounce,_,_ in cases():
        yield label,t,f,el,az,batch,bounce
    for label,t,el in grids():
        yield label,t,3.4,el,np.arange(0.,360.,5.),[1.,3.4],1
if __name__=='__main__':
    from probe import checked
    from contextlib import nullcontext
    with (checked() if sys.argv[1]=='trial' else nullcontext()):
        tabulate(sys.argv[1],replay())
