"""Trial, in memory only: the way along the skin goes on over sharp INWARD bends, whose turn then counts against the rounding's."""
from lib import *
import types
from GRIM_Backend.po.calculation import mesh_estimate as ME
text=Path(SR.__file__).read_text()
one="self.ends = border | sharp & ((turn < 0.0) | (turn > math.radians(_DRAWN_EDGE)))"; two="goes_on &= ~(sharp & ((self.turn[number] < 0.0) | (along < _ACROSS)))"
assert one in text and two in text
new=text.replace(one,"self.ends = border | sharp & (turn > math.radians(_DRAWN_EDGE))").replace(two,"goes_on &= ~(sharp & ((turning is not None) & (self.turn[number] < 0.0) | (along < _ACROSS)))")
M=types.ModuleType('trial'); M.__dict__['__name__']='GRIM_Backend.po.calculation.trial'; exec(compile(new,'trial','exec'),M.__dict__)
def three(tri,L,g,span=1.):
    o,n=(db(field(tri,L,g,r)[:,0,:2],span) for r in (False,True)); keep=ME.Roundings; ME.Roundings=M.Roundings
    try: f=db(MeshBody(MeshShape(tri),bounces=1).fields(L,[g],workers=1)[:,0,:2],span)
    finally: ME.Roundings=keep
    return o,n,f
def show(name,ex,vs,some):
    print(f'{name:40s} '+' | '.join(f'{lab} HH {(v-ex)[some[:,1],1].mean():+.1f} max {np.abs((v-ex)[some[:,1],1]).max():.1f} {100*np.mean(np.abs(v-ex)[some[:,1],1]<=3):.0f}% VV {(v-ex)[some[:,0],0].mean():+.1f} max {np.abs((v-ex)[some[:,0],0]).max():.1f} {100*np.mean(np.abs(v-ex)[some[:,0],0]<=3):.0f}%' for lab,v in zip(('old','new','trial'),vs)),flush=True)
src=open('c1.py').read(); a2=open('a2.py').read().split("part=sys.argv[2]")[0].split('from lib import *')[1]; exec(a2)
ang=np.arange(0,181,2.); L2=looks2(ang)
r=.04-1e-5; rib=lambda t,h,n: orient(rounded([(-3,0),(-t/2,0),(-t/2,h),(t/2,h),(t/2,0),(3,0),(2.5,-.5),(-2.5,-.5)],[0,0,t/2-1e-5,t/2-1e-5,0,0,0,0],n))
for t,h in ((.08,.125),(.08,.25)):
    for g in (1.5,3.):
        p=rib(t,h,6); ex=exact2(p,g,ang); show(f'rib {t} x {h} in, {g} GHz',ex,three(extruded(p),L2,g,2.),ex>ex.max(0)-20)
w=3.; p=orient(rounded([(-6,-.25),(-5,0),(-w/2,0),(-w/2,.125),(w/2,.125),(w/2,0),(5,0),(6,-.25),(5,-.5),(-5,-.5)],[0,0,0,.04,.04,0,0,0,0,0],6))
for g in (1.5,3.): ex=exact2(p,g,ang); show(f'doubler 1/8 in, rounded .04, {g} GHz',ex,three(extruded(p),L2,g,2.),ex>ex.max(0)-20)
p=orient(rounded([(-6,0),(-5.5,.125),(6,.125),(6,-.125),(-5.5,-.125)],[0,0,.1249,.1249,0],6)); ex=exact2(p,3.,ang); show('fin 12 x .25 in, 3 GHz',ex,three(extruded(p),L2,3.,2.),ex>ex.max(0)-20)
asp=np.arange(0,31,2.); nose=ogive(4,20,40); a=lambda *v:[tuple(q) for q in arc(*v)]; h,r=.0625,.015; R2=4+h
line=nose+[(4,-30)]+a(R2-r,-30-r,r,90,-90,6)+[(R2,-48),(0,-48)]
for g in (1.5,): ex=exact3(line,g,asp); show(f'rocket, step 1/16 in, {g} GHz, 0-10 deg',ex,three(turned(line,48),looks3(asp),g),np.stack([asp<=10]*2,1))
