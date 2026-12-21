"""Extra unmodified fixture controls. The separated geometry is a negative control."""
from group38 import *
from cases import cases
def more():
    for name in ['lens2','pinch1','mild2','test19','test25','sister0','lobes1']:
        args=(name,int(cases[name].split(',')[0]),'sample','base',20261017)
        yield from one(args,('dense','grouped'))
if __name__=='__main__':stream(sys.argv[1],more())
