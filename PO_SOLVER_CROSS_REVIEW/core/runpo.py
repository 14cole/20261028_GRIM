from models import *
def stl(p,t):
 p.write_text("solid t\n"+''.join("facet normal 0 0 0\nouter loop\n"+''.join("vertex %.17g %.17g %.17g\n"%tuple(v) for v in tri)+"endloop\nendfacet\n" for tri in t)+"endsolid t\n")

from start import m,rb,radar_frame_basis,time,Path,db
import json,sys
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1
def run(kind,n,f,hybrid=False,b=None):
 tag='%s_%s_%d_%s'%(kind,f,n,'hyb' if hybrid else 'all' if b is None else b)
 file=Path('po_'+tag+'.grim')
 if file.exists():return
 p=Path(kind+str(n)+'.stl')
 stl(p,model(kind,n))
 t=time.perf_counter()
 try:
  info=m.estimate_body_from_mesh(p,units='meters',output_grim=file,frequencies_ghz=[float(f)],azimuths_deg=A,elevations_deg=E,round_body=hybrid,bounces=b)
  print(tag,round(time.perf_counter()-t,3),info['triangle_count'],info['sharp_edge_count'],info['warnings'],flush=True)
 except ValueError as e:print(tag,'failed',e,flush=True)
if __name__=='__main__':
 for case in sys.argv[1:]:
  kind,f,n,mode=case.split('/')
  run(kind,int(n),f,mode=='hyb',int(mode) if mode.isdigit() else None)
