from start import *
import trimesh
T,idx,names=read_surface_blocks(str(rocket));T*=.0254
print(names,len(T),np.unique(idx,return_counts=True))
for mask in [np.ones(len(T),bool)]+[idx==i for i in np.unique(idx)]:
 t=T[mask]
 obj=trimesh.Trimesh(t.reshape(-1,3),np.arange(len(t)*3).reshape(-1,3))
 print(len(t),obj.bounds,obj.euler_number,obj.is_volume,obj.is_watertight,obj.is_winding_consistent,np.percentile(obj.edges_unique_length,[1,20,50,90,99,100]))
from cyclic import order,mesh
for n in [4,2]:
 try:
  perm,ids,sgn=order(T,n)
  print('verified order',n,ids.shape)
 except (AssertionError,KeyError):print('connectivity fails',n)
print('dims',mesh(T)[-1])
print('radial coordinates',np.unique(np.linalg.norm(T[:,:,[0,2]].reshape(-1,2),axis=1).round(7)).size)
print('levels',np.unique(T[:,:,1].round(6)))
