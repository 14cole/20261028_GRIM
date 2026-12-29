"""t12.py TREE: things inside open tubes, and parts in the way: engine face, plates, hubs, struts, rings inside"""
from bod import *
L,R=1.6,.1; nose=ogive(L,R,.4); H=1.2; W=.004; print(TREE)
shell=[*nose,(R,H),(R,0),(R-W,0),(R-W,.9),(0,.9)]            # one solid, open at the rear, 0.9 m deep
S=('body',rev(shell,36,3),shell); ri=R-W
def disk(z,r,t=.01): return [(0,z+t),(r,z+t),(r,z),(0,z)]
def P(line,n=30,a=5,kind='body'): return (kind,rev(line,n,a),line)
judge('open tube, one solid',[S])
judge('open tube, plate across it, touches the wall',[S,P(disk(.4,ri))])
judge('open tube, plate 1 mm off the wall',[S,P(disk(.4,ri-.001))])
judge('open tube, plate 5 mm off the wall (engine face)',[S,P(disk(.4,ri-.005),kind='left')])
judge('open tube, plate 20 mm off the wall',[S,P(disk(.4,ri-.02),kind='left')])
hub=[(0,.35),(.03,.3),(.03,.1),(0,.05)]; judge('open tube, plate across it and a hub on struts behind it',[S,P(disk(.4,ri)),P(hub,kind='left')])
judge('open tube, hub that touches the plate',[S,P(disk(.4,ri)),P([(0,.4),(.03,.4),(.03,.1),(0,.05)])])
judge('open tube, plate and nozzle ring that touches it',[S,P(disk(.4,ri)),P([(.03,.4),(.06,.1),(.056,.1),(.026,.4),(.03,.4)])])
judge('open tube, ring on struts inside it',[S,P(disk(.4,ri)),P(tube(.05,.054,.1,.3),kind='left')])
judge('open tube, liner that touches the wall, 1 mm',[S,P(tube(ri-.001,ri,.05,.5))])
judge('open tube, liner 3 mm, flush with the rear end',[S,P(tube(ri-.003,ri,0,.5))])
judge('open tube, plug that sticks out behind',[S,P([(0,.3),(ri,.3),(ri,-.05),(0,-.05)])])
judge('open tube, plug with 1 mm play that sticks out',[S,P([(0,.3),(ri-.001,.3),(ri-.001,-.05),(0,-.05)])])
judge('open tube, thin rod out of the rear, touches a plate',[S,P(disk(.4,ri)),P([(0,.4),(.01,.4),(.01,-.3),(0,-.3)])])
pipe=[(R,1.6),(R,0),(R-W,0),(R-W,1.6),(R,1.6)]; judge('pipe open at both ends with a plate inside',[('body',rev(pipe,36,3),pipe),P(disk(.8,ri))])
judge('pipe open at both ends, plate, spike in front on the axis',[('body',rev(pipe,36,3),pipe),P(disk(.8,ri)),P([(0,1.75),(.04,1.6),(.04,.8),(0,.8)])])
