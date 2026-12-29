import numpy as np, time, os
from pathlib import Path
from GRIM_Backend.po.calculation import mesh_estimate as m, round_body as rb
from GRIM_Backend.geometry.surface import read_surface_blocks
from ghost_backend.assembly.fields import radar_frame_basis
from ghost_backend.execution.options import fresh_cpu_budget
ex=Path(m.__file__).parents[1]/'example'
rocket=ex/'rocket.exo'
coat={'nose':ex/'magnetic_100mil.csv','body':None,'fins':ex/'dielectric_100mil.csv'}
def db(a):return 10*np.log10(4*np.pi*abs(a)**2+1e-100)
def run(mesh=rocket,units='in',a=[0,37,90,220],e=[0],f=[1,5,10],out='x.grim',**kw):
 t=time.time()
 info=m.estimate_body_from_mesh(mesh,units=units,output_grim=out,frequencies_ghz=f,azimuths_deg=a,elevations_deg=e,**kw)
 print(round(time.time()-t,3),info,flush=True)
 with np.load(info["output"]) as z:return z['rcs_complex']
if __name__=='__main__':
 print(m.C0,fresh_cpu_budget(interactive=True))
 print(db(run()))
 print(db(run(block_coatings=coat)))
