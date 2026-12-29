"""Parametric, closed, faceted calibration bodies. Mesh coordinates in meters."""
import numpy as np
A=np.array([0,15,35,55,75,85,90,100,125,155,180,210,240,260,270,280,300,330])
E=np.array([0,15,30,60])
variants=['plain','four','wing','fore','aft','cup','combined','straight']
def model(kind,n=1):
 assert kind in variants
 radius=.048
 height=[(0,.32),(.016,.27),(.032,.22),(.048,.17)]
 height.extend((radius,x) for x in np.arange(12,-32,-4)*.01)
 height.extend([(.04,-.32)])
 if kind in ['cup','combined']:
  height.extend([(.026,-.32),(.026,-.285),(.026,-.25),(0,-.25)])
 else: height.append((0,-.32))
 # Build in fixed planar panels. All integer refinements leave the surface unchanged.
 panels=[]
 def patch(points,u=n,v=n):
  panels.append((points,u,v))
 def p(i,j):
  a=(i%16-.5)*np.pi/8
  r,y=height[j];return np.array([r*np.cos(a),y,r*np.sin(a)])
 cuts=[]
 if kind in ['four','fore','aft','cup','combined','straight']:
  for i in range(0,16,4):
   cuts.append((i,11,1,3,.072,(0. if kind=='straight' else -.022), .68))
 if kind=='wing':
  for i in (0,8):
   cuts.append((i,8,1,5,.125,-.055,.56))
 if kind in ['fore','aft','combined']:
  cuts.append((4,5 if kind!='aft' else 8,1,2,-.033,0.,1.))
 used=set()
 for i,j,w,h,ext,sweep,taper in cuts:
  a=i*np.pi/8
  r=max(1,round(abs(ext)/.04))*n
  def point(ii,jj,z):
   v=p(i+ii,j+jj)
   return v+z*np.array([ext*np.cos(a),sweep+(1-taper)*(.5*(height[j][1]+height[j+h][1])-v[1]),ext*np.sin(a)])
  for x in range(w):
   for y in range(h):
    used.add((i+x,j+y))
    patch([point(ii,jj,1) for ii,jj in [(x,y),(x+1,y),(x+1,y+1),(x,y+1)]])
  border=[(x,0) for x in range(w)]+[(w,y) for y in range(h)]+[(x,h) for x in range(w,0,-1)]+[(0,y) for y in range(h,0,-1)]
  for one,two in zip(border,border[1:]+border[:1]):
   patch([point(*one,0),point(*two,0),point(*two,1),point(*one,1)],n,r)
 for j in range(len(height)-1):
  for i in range(16):
   if (i,j) not in used:patch([p(i,j),p(i+1,j),p(i+1,j+1),p(i,j+1)])
 triangles=[]
 for (a,b,c,d),u,v in panels:
  if np.linalg.norm(a-b)<1e-9:a,b,c,d=c,d,a,b
  if np.linalg.norm(c-d)<1e-9:
   def node(i,j):return a+(b-a)*(i/u)+(c-a)*(j/u)
   for i in range(u):
    for j in range(u-i):
     triangles.append([node(i,j),node(i+1,j),node(i,j+1)])
     if i+j<u-1:triangles.append([node(i+1,j),node(i+1,j+1),node(i,j+1)])
  else:
   def node(i,j):
    x=i/u;y=j/v
    return (1-y)*((1-x)*a+x*b)+y*((1-x)*d+x*c)
   for i in range(u):
    for j in range(v):
     aa,bb,cc,dd=node(i,j),node(i+1,j),node(i+1,j+1),node(i,j+1)
     triangles.extend([[aa,bb,cc],[aa,cc,dd]])
 return np.array(triangles).round(13)
if __name__=='__main__':
 import trimesh,independent
 for kind in variants:
  for n in [1,2,3]:
   t=model(kind,n);_,_,N=independent.mesh(t)
   obj=trimesh.Trimesh(t.reshape(-1,3),np.arange(len(t)*3).reshape(-1,3))
   print(kind,n,len(t),N,obj.is_volume,obj.volume,obj.euler_number)
