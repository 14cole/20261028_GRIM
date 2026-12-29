"""bars.py TREE: long bars and strips that are small against the wavelength, with small fillets, against the exact 2-D solution"""
import sys; a=list(sys.argv); sys.argv=[a[0],a[1],'0','0']
from sect import *
ang=np.arange(0,91,5.); full=np.arange(0,360,5.)
def bar(a,b,r,n): return orient(fillet([(-a/2,-b/2),(a/2,-b/2),(a/2,b/2),(-a/2,b/2)],[r]*4,[n]*4))
print('bar a x b, fillet r, all in wavelengths; level in dBsm of 2 m... per m; largest over the looks 0-90 and mean difference to exact')
g=3.; wl=11.80285/g
for a,b,r in ((.05,.05,.01),(.1,.1,.01),(.1,.1,.03),(.15,.15,.02),(.2,.2,.03),(.3,.3,.03),(.5,.5,.03),(.1,.03,.015),(.2,.03,.015),(.3,.03,.015),(.4,.03,.015),(.5,.03,.015),(.1,.03,.01),(.2,.05,.01),(.3,.1,.02),(.12,.06,.02),(.08,.02,.0099),(.15,.1,.04)):
    ex=exact2(bar(a*wl,b*wl,r*wl,10),g,full); out=[]
    for n in (1,3,4,6,12):
        p=bar(a*wl,b*wl,r*wl,n) if n>1 else bar(a*wl,b*wl,0,1); B=MeshBody(MeshShape(extruded(p,2.)),bounces=1); o,w=(db(field(B,looks2(full),g,q)[:,0,:2],2.) for q in (False,True))
        out.append(('sharp    ' if n==1 else f'{n:2d} st ')+' '.join(f'{pol} '+(f'{np.mean((o-ex)[:,k]):+5.1f}/{np.abs((o-ex)[:,k]).max():4.1f}>' if n>1 else '')+f'{np.mean((w-ex)[:,k]):+5.1f}/{np.abs((w-ex)[:,k]).max():4.1f}' for k,pol in ((1,'H'),(0,'V'))))
    print(f'{a:.2f}x{b:.2f} r{r:.3f} exact H {ex[:,1].max():5.1f} V {ex[:,0].max():5.1f}: '+' | '.join(out),flush=True)
