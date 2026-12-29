from t1 import D,imp
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_single_polarization as solve
from ibc.io import write_impedance_batch
from pathlib import Path
import numpy as np, time,sys
from shapely.geometry import box,Point,Polygon
import shapely
wl=D['lambda_m']
def points(shape,t,N):
 # N panels per air wavelength, increase curve sampling with mesh
 if isinstance(shape,float):
  n=max(36,4*round(2*np.pi*(shape-t)*N/4))
  z=(shape-t)*np.exp(-2j*np.pi*np.arange(n)/n)
  return np.c_[z.real,z.imag]
 q=max(4,int(.33*N))
 if shape=='strip':
  g=box(-1.52,-.05,1.52,.05).buffer(.18-t,quad_segs=q)
 elif shape=='foil':
  h=np.linspace(0,np.pi,max(50,int(3.6*N)))
  x=.5*(1-np.cos(h))
  y=(.2969*np.sqrt(x)-.126*x-.3516*x*x+.2843*x**3-.1036*x**4)
  g=Polygon(4.4*np.c_[np.r_[x,x[-2:0:-1]],np.r_[y,-y[-2:0:-1]]]).buffer(-t)
 else:
  g=Point(0,0).buffer(.55,quad_segs=3*q).union(box(-1.34,-.04,1.34,.04)).union(box(-.04,-1.34,.04,1.34)).buffer(.17-t,quad_segs=q)
 from shapely.geometry.polygon import orient
 return np.array(orient(g,sign=-1).exterior.coords)[:-1]
def contour(shape,t,N,typ):
 pts=points(shape,t,N)*wl
 pairs=[]
 for a,b in zip(pts,np.roll(pts,-1,axis=0)):
  count=1 if isinstance(shape,float) else int(np.ceil(np.linalg.norm(a-b)*N/wl))
  nodes=np.linspace(a,b,count+1)
  pairs.extend(dict(x1=x,y1=y,x2=X,y2=Y) for (x,y),(X,Y) in zip(nodes,nodes[1:]))
 return dict(name='s'+str(typ),properties=list(map(str,[typ,1,int(typ==2),2 if typ!=2 else 0,0])),point_pairs=pairs)
def run(shape,name,p,mode,N):
 t,e,u,z=D['medium'][name]
 f=D['fGHz']
 if mode=='local':
  Z=imp(name)
  path=Path(f'out/t1-{name}-{p}.csv')
  write_impedance_batch([(path,[(f,Z.real,Z.imag)])])
  snap=dict(segments=[contour(shape,0,N,2)],ibcs=[['1',path.name]])
 else:
  snap=dict(segments=[contour(shape,0,N,3),contour(shape,t,N,4)],dielectrics=[list(map(str,[2,*e,*u]))])
 b=time.monotonic()
 res=solve(snap,[f],D['angles_deg'],'TM' if p=='E' else 'TE',geometry_units='m',material_base_dir=str(Path('out').resolve()))
 a=np.array([s['rcs_amp_real']+1j*s['rcs_amp_imag'] for s in res['samples']])
 d=np.array([s['rcs_db'] for s in res['samples']])-10*np.log10(wl)
 print(shape,name,p,mode,N,res['metadata']['panel_count'],round(time.monotonic()-b,2),d.min(),d.max(),flush=True)
 return np.c_[d,a.real,a.imag]
def job(shape,name,p,mode,N):
 path=Path(f'out/t1_{shape}_{name}_{p}_{mode}_{N}.txt')
 if not path.exists():np.savetxt(path,run(shape,name,p,mode,N))
if __name__=='__main__':
 for shape in sys.argv[1:]:
  if shape[0].isdigit() or shape.startswith('.'):shape=float(shape)
  for name in ['thick','mag','high','thin','matched','invisible']:
   for p in 'HE':
    for N in ([18,30] if shape==.23 else [20,32]):
     for mode in ['local','layer']: job(shape,name,p,mode,N)
