from measure import *
from scipy.special import jv,hankel2
n=np.arange(-26,27)
c=4j*np.sum((-1.)**n*jv(n,k*.05)/hankel2(n,k*.05))
print('exact intact circle',c)
def data(name):
    a,b=np.load(here/(name+'.npy'))
    # The independent double layer uses -iH/4. The stored B multiplies +iH/4.
    if name.startswith('q'):a,b=-a,-b
    print(name, 'plain vs exact smooth complex error',max(abs(a/c-1)))
    assert max(abs(a/c-1))<.001
    return b-a
g,i,low,mid,p=[data(tag) for tag in ['meters','inches','q4','q6','q8']]
def err(x,y):return max(abs(x-y))/max(abs(circ))
for tag,x,y in [('unit',g,i),('first',low,mid),('last',mid,p),('all',g,circ),('drawing',p,circ),('solver',g,p),('fault',1.01*p,p)]:
    print(tag,err(x,y)*100,'percent, max dB',max(abs(20*np.log10(abs(x/y)))))
print('meets conservative majority test',err(g,p)+.0005<.5*err(g,circ))
assert err(mid,p)<.0005 and err(1.01*p,p)>.0005
for a,x,y,z in zip(deg,g,p,circ):
    print(a,'magnitudes GHOST, polygon, smooth',abs(x),abs(y),abs(z),'depth',20*np.log10(max(abs(circ))/abs(z)))
