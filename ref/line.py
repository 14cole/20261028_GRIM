from .fields import *
def line(e,m,d,f,fc=0):
    # matched air ports TE10. solve four linear boundary equations.
    out=[]
    for v in f:
        z=np.sqrt(e*m-(fc/v)**2+0j)
        y=z/m
        p=np.exp(-1j*k*d*z*v)
        b=np.sqrt(1-(fc/v)**2)
        r,t,*_=np.linalg.solve([[1,0,-1,-1],[-b,0,-y,y],[0,1,-p,-1/p],[0,b,-y*p,y/p]],[-1,-b,0,0])
        out.append([r,t,t,r])
    return np.array(out)
def dispersion(f):
    return 2+3/(1+1j*f/5),1+2/(1-(f/8)**2+.1j*f/8)
