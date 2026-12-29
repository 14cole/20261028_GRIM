from .fields import *
from numpy.polynomial import Polynomial as P
from scipy.integrate import quad

def depol(r):
    # semiaxes (1,1,r). longitudinal factor from ellipsoid integral.
    z=quad(lambda t:r/2/(t+1)/(t+r*r)**1.5,0,np.inf,epsabs=1e-12,epsrel=2e-12)[0]
    return z,(1-z)/2

def brugg(a,b,w,L=(1/3,),steps=250):
    # follow self-consistent solution by increasing inclusion fraction
    X=P([0,1])
    den=[X*(1-l)+q*l for q in [a,b] for l in L]
    terms=[(q-X)*np.prod([v for j,v in enumerate(den) if i!=j]) for i,q in enumerate([a]*len(L)+[b]*len(L))]
    A,B=sum(terms[:len(L)]),sum(terms[len(L):])
    y=a
    for t in np.linspace(0,w,steps+1)[1:]:
        roots=((1-t)*A+t*B).roots()
        roots=roots[roots.imag<1e-9]
        y=roots[np.argmin(abs(roots-y))]
    return y

def rule(a,b,w,how):
    if how=='MG':
        u=w*(b-a)/(b+2*a)
        return a*(1+2*u)/(1-u)
    if how=='B':return brugg(a,b,w)
    if how=='L':return ((1-w)*complex(a)**(1/3)+w*complex(b)**(1/3))**3
    if how=='log':return np.exp((1-w)*np.log(complex(a))+w*np.log(complex(b)))
    if how=='parallel':return (1-w)*a+w*b
    if how=='series':return 1/((1-w)/a+w/b)

def recipes():
    for a,b in [(2,12),(12,2),(2-.2j,9-3j),(1-.001j,-3-.001j),(-2-.1j,-11-.3j),
             (3-.1j,.0001-.0001j),(4-.3j,4-.3j)]:
        for w in [.01,.25,.5,.8,.99]:
            for how in ('MG','B','L','log','parallel','series'):
                y=rule(a,b,w,how)
                if how=='B':
                    assert abs((1-w)*(a-y)/(a+2*y)+w*(b-y)/(b+2*y))<1e-8
                    assert abs(y-brugg(a,b,w,steps=517))<1e-8
                if a in [2,12] and b in [2,12]:
                    assert rule(a,b,w,'series')-1e-10<=y.real<=rule(a,b,w,'parallel')+1e-10
                yield a,b,w,how,y

def mixsearch():
    for how in ['MG','parallel','series','log','L']:
        for d in [.001,.002,.004,.007]:
            for i in range(21):
                e=rule(2-.05j,13-4j,i/20,how)
                score=db([results([(d,e,1)],f)[2] for f in [8,9,10,11,12]])
                yield how,d,i,score.mean(),score.max()
