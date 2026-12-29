"""Share of the lit cross-section of the pipe that GRIM drops because a tube 'meets the skin from inside', at 4 and 10 GHz, as in GRIM and with the parts of split tubes put back on the skin."""
import sys
from po_bodies import *
from GRIM_Backend.geometry.frames import to_axis_frame, CAD2AXIS
from GRIM_Backend.po.calculation import mesh_estimate as me
import po_reland as reland
a,R,depth,L=0.12,0.15,0.6,4.0
o=ogive_line(L,R,0.6,24)[:-2]; line=np.concatenate([o,[(R,0),(a,0),(a,depth),(0,depth)]])
old=me._Bounces._next; st={}
def _next(self,tubes,look,impedance,cancel_check):
    dot=lambda a,b: np.einsum("ij,ij->i",a,b)
    normal,_=self._skin(tubes.face,tubes.point,tubes.steps); ray=tubes.ray-2*dot(tubes.ray,normal)[:,None]*normal
    on=dot(ray,self.shape.normals[tubes.face])>1e-6
    hit,_=self.occluder.nearest(tubes.point[on]+self.lift*self.shape.normals[tubes.face[on]],ray[on],self.occluder.bias,cancel_check)
    s=tubes.start[on]; q=hit>=0; inw=np.zeros(len(hit),bool); inw[q]=dot(ray[on][q],self.shape.normals[hit[q]])>=-1e-6
    split=tubes.halvings[on]<me._HALVINGS
    st["dropped, was split"]=st.get("dropped, was split",0)+s[inw&split].sum()/2; st["dropped, never split"]=st.get("dropped, never split",0)+s[inw&~split].sum()/2
    st["leaves"]=st.get("leaves",0)+s[hit<0].sum()/2
    return old(self,tubes,look,impedance,cancel_check)
me._Bounces._next=_next
for sides,step in ((72,0.05),(36,0.15)):
    T=revolve(refine_line(line,step),sides); T=T if volume(T)>0 else T[:,::-1]
    shape=me.MeshShape(to_axis_frame(T)); b=me.MeshBody(shape,bounces=None)
    for g in (4.,10.):
        for off in (20.,40.,56.):
            for m in ("grim","fix"):
                (reland.on if m=="fix" else reland.off)(); st.clear()
                t=math.radians(180-off); d=np.array([[math.sin(t),0,math.cos(t)]])@rot((0,0,1),2.9).T
                b.fields(d@CAD2AXIS.T,np.array([g]),workers=1); ap=math.pi*a*a*math.cos(math.radians(off))
                print(f"{sides} sides, {g:.0f} GHz, {off:.0f} off the tail, {m:4s}: of the pipe's opening {ap*1e4:.0f} cm2:",{k:f"{100*v/ap:.0f}%" for k,v in st.items()},"warned:",b.left_over.round(3),"bounces",b.most_bounces)
