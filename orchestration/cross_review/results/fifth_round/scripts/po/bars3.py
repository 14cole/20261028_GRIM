"""bars3.py TREE GHZ...: small bars of the same electrical size at several frequencies; mean and largest error over all 2-D looks within 20 dB of the peak"""
from shapes17 import *
ang=np.arange(0,361,6.)[:-1]
def bar(w,h,r,n): 
    return orient(np.r_[arc(w/2-r,h/2-r,r,90,-90,n),arc(w/2-r,-h/2+r,r,0,-90,n),arc(-w/2+r,-h/2+r,r,270,-90,n),arc(-w/2+r,h/2-r,r,180,-90,n)])
for w,h,r in ((.15,.10,.04),(.15,.15,.02),(.10,.10,.03)):
    for g in [float(v) for v in sys.argv[2:]]:
        wl=11.80285/g; ex=exact2(bar(w*wl,h*wl,r*wl,24),g,ang); fine=exact2(bar(w*wl,h*wl,r*wl,48),g,ang); out=[]
        for n in (3,6,12,24):
            t=extruded(bar(w*wl,h*wl,r*wl,n),2.); o,a=(db(field(t,looks2(ang),g,q,)[:,0,:2],2.)-ex for q in (False,True)); s=[ex[:,k]>ex[:,k].max()-20 for k in (0,1)]
            out.append(f'{n:2d} steps VV {o[s[0],0].mean():+.1f}({np.abs(o[s[0],0]).max():.1f})>{a[s[0],0].mean():+.1f}({np.abs(a[s[0],0]).max():.1f}) HH {o[s[1],1].mean():+.1f}>{a[s[1],1].mean():+.1f}({np.abs(a[s[1],1]).max():.1f})')
        print(f'bar {w}x{h} wl r {r} wl, {g:5.2f} GHz (exact moves {np.abs(fine-ex).max():.2f}): '+' | '.join(out),flush=True)
