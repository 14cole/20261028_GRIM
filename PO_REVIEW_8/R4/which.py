"""Change just one resolution setting, then combine the two mesh changes."""
import sys
from fast import fixed,HERE
def run(n,p,M,f):
    fixed.HERE=HERE
    normal=fixed.compress.run
    def vary(n,f,original,**kwargs):
        kwargs['cap2']=M-4
        return normal(n,f,M,**kwargs)
    fixed.compress.run=vary
    fixed.solve(n,f,p,'M'+str(M))
if __name__=='__main__':run(*map(int,sys.argv[2:]))
