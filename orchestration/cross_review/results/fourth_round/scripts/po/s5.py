"""FINDING. A long flat fin with a half-round front in N steps and a rear cut square: one mesh whose facets are one triangle wide, and the same
with every triangle split into four. The skin is the same to the last digit, so the return has to be the same. s5.py TREE [N ...]"""
from lib import *
src=open('i1.py').read(); exec(src[src.index('def split4'):src.index('def rz')])
def section(chord,t,n):
    h,x,a=t/2,chord/2,np.radians(np.linspace(90,-90,n+1)); return np.r_[[[-x,h]],np.c_[x-h+h*np.cos(a),h*np.sin(a)],[[-x,-h]]]
if __name__=='__main__':
    ang=np.arange(0,181,1.); L=looks2(ang); rule=SR is not None
    print('PO less exact (GHOST 2-D), HH / VV, mean over 0-60 deg from the front and share within 3 dB; then the largest change by the split at looks within 20 dB of the peak')
    for chord,t in ((12,.25),(12,.5),(3,.125),(3,.25)):
        for g in (3.,6.,10.):
            ex=exact2(orient(section(chord,t,24)),g,ang); some=ex>ex.max(axis=0)-20
            for n in [int(v) for v in sys.argv[2:]] or (4,5):
                m=extruded(orient(section(chord,t,n))); v={k:db(field(x,L,g,r)[:,0,:2],2.) for k,x,r in (('old',m,False),('new',m,True),('new split',split4(m),True))}
                off={k:f'{k} '+' / '.join(f'{(x-ex)[ang<=60,p].mean():+.1f} {100*np.mean(np.abs(x-ex)[ang<=60,p]<=3):.0f}%' for p in (1,0)) for k,x in v.items()}
                d=np.abs(v['new split']-v['new'])
                far=[(np.abs(v['new']-ex)<=3)&(np.abs(v['new split']-ex)>3)&some,(np.abs(v['new']-ex)>3)&(np.abs(v['new split']-ex)<=3)&some]
                at=[np.argmax(np.where(some[:,p],d[:,p],0)) for p in (1,0)]
                print(f'{chord}x{t} in, {g:g} GHz, {n} steps: '+', '.join(off.values())+' | split changes '+' / '.join(f'{d[i,p]:.1f} dB at {ang[i]:.0f} deg (exact {ex[i,p]:.1f}, old {v["old"][i,p]:.1f}, new {v["new"][i,p]:.1f}, split {v["new split"][i,p]:.1f})' for i,p in zip(at,(1,0)))+f' | leave 3 dB by the split HH {far[0][:,1].sum()} VV {far[0][:,0].sum()}, come within HH {far[1][:,1].sum()} VV {far[1][:,0].sum()} of {some[:,1].sum()} {some[:,0].sum()}',flush=True)
