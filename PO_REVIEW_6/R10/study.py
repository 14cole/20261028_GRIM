"""Time the Round 2 R12 workloads and a complete-vehicle control using two pinned commits."""
import csv
import time
import os
import resource
import sys
from pathlib import Path
from tempfile import TemporaryDirectory
import numpy as np
ROOT=Path(sys.argv[1]).resolve()
REV=sys.argv[2]
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(ROOT),str(ROOT/'tools/GHOST')]
from GRIM_Backend.po.calculation import mesh_estimate as m
from GRIM_Backend.geometry.surface import read_surface_blocks
from GRIM_Backend.tests.test_assembly_features import box,write_stl
from ghost_backend.execution import options
options.fresh_cpu_budget=lambda **kw:1
assert Path(m.__file__).is_relative_to(ROOT)
if REV=='native':assert m.native_phase.available()
else:assert not hasattr(m,'native_phase')
EXAMPLE=ROOT/'GRIM_Backend/po/example'
F=np.linspace(1,10,50)
EL=np.array([0.,10.,20.,30.])
COATS=['magnetic','dielectric']

def fixtures(suite,folder):
    if suite=='fins':
        for name,taper,sweep in [('rectangular',1.,0.),('tapered',.55,0.),('swept',.55,-.045)]:
            t=box((.105,.18,.005))
            tip=t[:,:,0]>0
            t[:,:,1][tip]=t[:,:,1][tip]*taper+sweep
            path=folder/(name+'.stl')
            write_stl(path,t)
            yield path,'meters'
    elif suite=='vehicles':
        source,blocks,names=read_surface_blocks(str(EXAMPLE/'rocket.exo'))
        for name,offset in [('forward',2.),('standard',0.),('aft',-1.)]:
            t=source.copy()
            r=np.linalg.norm(t[:,:,[0,2]],axis=2)
            u=np.clip(((np.abs(t[:,:,0])+np.abs(t[:,:,2]))/np.sqrt(2)-3.)/6.,0.,1.)
            u[blocks!=names.index('fins')]=0.
            u[r<=3.+1.e-8]=0.
            t[:,:,1]+=u*offset
            path=folder/(name+'.stl')
            write_stl(path,t)
            shape=m.MeshShape(m.to_axis_frame(t))
            assert shape.open_part_count==0
            yield path,'inches'
    else:raise ValueError(suite)

def solve(suite):
    az=np.arange(360) if suite=='fins' else np.arange(7,360,30)
    fs=F if suite=='fins' else F[[0,11,23,37,49]]
    data=dict(az=az,el=EL,GHz=fs)
    rows=[]
    with TemporaryDirectory(dir=os.environ.get('TMPDIR')) as work:
        folder=Path(work)
        inputs=list(fixtures(suite,folder))
        start=time.perf_counter(),time.process_time()
        for mesh,units in inputs:
            for coat in COATS:
                path=EXAMPLE/f'{coat}_100mil.csv'
                key=f'{mesh.stem}_{coat}'
                at=time.perf_counter(),time.process_time()
                info=m.estimate_body_from_mesh(mesh,units=units,output_grim=folder/f'{key}.grim',
                     frequencies_ghz=fs,azimuths_deg=az,elevations_deg=EL,coating=path)
                with np.load(info['output']) as a:
                    z=a['rcs_complex']
                assert z.shape==(len(az),4,len(fs),3) and np.isfinite(z).all()
                data[key]=z
                now=time.perf_counter(),time.process_time()
                row=[suite,REV,mesh.stem,coat,info['triangle_count'],len(fs),len(az),len(EL),
                     now[0]-at[0],now[1]-at[1],now[0]-start[0],now[1]-start[1],
                     resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024,' | '.join(info['warnings'])]
                rows.append(row)
                print(row,flush=True)
    folder=Path(os.environ['TMPDIR']) if REV=='native' else HERE
    np.savez_compressed(folder/f'{suite}_{REV}.npz',**data)
    with (HERE/f'{suite}_{REV}.csv').open('w') as file:
        w=csv.writer(file,lineterminator='\n')
        w.writerow('suite method shape coating triangles frequencies azimuths elevations wall_s cpu_s cumulative_wall_s cumulative_cpu_s peak_MiB warnings'.split())
        w.writerows(rows)
if __name__=='__main__':solve(sys.argv[3])
