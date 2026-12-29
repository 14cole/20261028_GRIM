"""Jumps: over the radius of a rounding, over look angle in 0.1 degrees, over the number of steps."""
from lib import *
a2=open('a2.py').read().split("part=sys.argv[2]")[0].split('from lib import *')[1]; exec(a2)
shapes=load(R/'PO_thin_edges/shapes.py'); box=load(R/'UPD-212/rounded_block.py')['block']
def two(tri,L,g): return [db(field(tri,L,g,r)[:,0,:2]) for r in (False,True)]
ang=np.arange(0,181,3.); L=looks2(ang); lam=WAVE/3/INCH
def corner(R_,n,kind):
    if kind=='fin': return orient(rounded([(-6,R_),(6,R_),(6,-R_),(-6,-R_)],[0,R_-1e-5,R_-1e-5,0],n//2))
    return orient(rounded([(-6,3),(6,3),(6,-3),(-6,-3)],[0,R_,R_,0],n))
for kind in ('fin','block'):
    for n in (6,16):
        rad=np.arange(.02,.58,.01); v=np.array([two(extruded(corner(x*lam,n,kind)),L,3.) for x in rad])      # radius, old/new, look, pol
        d=np.abs(np.diff(v,axis=0)); top=v.max(axis=2,keepdims=True); strong=(v[1:]>top[1:]-20)&(v[:-1]>top[:-1]-20); d=np.where(strong,d,0)
        # change of new beyond that of old
        for p,k in (('HH',1),('VV',0)):
            i=np.unravel_index(np.argmax(d[:,1,:,k]-d[:,0,:,k]),d[:,1,:,k].shape); print(f'{kind} {n} steps, radius .02 to .57 by .01 wavelengths, {p}: largest change new less old {d[i[0],1,i[1],k]-d[i[0],0,i[1],k]:.1f} dB, from {rad[i[0]]:.2f} at {ang[i[1]]:.0f} deg: old {v[i[0],0,i[1],k]:.1f} {v[i[0]+1,0,i[1],k]:.1f} new {v[i[0],1,i[1],k]:.1f} {v[i[0]+1,1,i[1],k]:.1f}',flush=True)
fine=np.arange(0,360,.1); a=np.radians(fine)
for el in (0.,10.):
    e=math.radians(el); LL=np.stack([np.cos(e)*np.cos(a),np.cos(e)*np.sin(a),np.full(len(a),np.sin(e))],1)
    for name,t in (('block, 6 steps',box((4,1.5,.6),1/16,6)),('swept fin, 6 steps',shapes['fin'](steps=6,**shapes['FINS']['the same with uneven triangles'])),('swept fin, 12 steps, round rear',shapes['fin'](root=12,tip=5,span=14,sweep=7,thick=.3,thick_tip=.1,steps=12))):
        o,n=(db(field(np.asarray(t),LL,3.,r)[:,0,:2]) for r in (False,True))
        for p,k in (('HH',1),('VV',0)):
            res=[]
            for v in (o,n):
                d=np.abs(np.diff(v[:,k])); ok=(v[1:,k]>v[:,k].max()-20)&(v[:-1,k]>v[:,k].max()-20); d=np.where(ok,d,0); i=d.argmax(); res.append(f'{d[i]:.2f} dB at {fine[i]:.1f}, {np.sum(d>.5)} over 0.5')
            print(f'{name}, el {el:.0f}, {p}: largest change in 0.1 deg old {res[0]}; new {res[1]}',flush=True)
