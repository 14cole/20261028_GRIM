"""Fresh path from production .geo loader and material records to a production-format .grim."""
import argparse, json, resource, runpy, sys, tempfile
from pathlib import Path
from time import perf_counter
import numpy as np

p=argparse.ArgumentParser()
p.add_argument('checkout',type=Path);p.add_argument('geometry',type=Path);p.add_argument('out',type=Path)
p.add_argument('--frequency-ghz',type=float,required=True);p.add_argument('--target',type=float,required=True)
p.add_argument('--angles',type=int,choices=(180,360),default=180)
p.add_argument('--reference-fixture',type=Path,help='Offline JSON geometry/material validation only')
p.add_argument('--reference-run',type=Path,help='Offline selector run directory containing record.json and fields.npz')
a=p.parse_args()
here=Path(__file__).resolve().parent
sys.path.insert(0,str(a.checkout.resolve()/'tools/GHOST'));sys.path.insert(0,str(here.parent/'nystrom'))
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.io.solver_export import export_solver_result
import coated  # Compare from warm library import and before reading input, as in the native harness.
a.out.mkdir(parents=True,exist_ok=False)
t0=perf_counter()
snapshot,material_dir=load_geometry_snapshot(str(a.geometry.resolve()),{})
assert len(snapshot['segments'])==2 and len(snapshot['dielectrics'])==1 and not snapshot['ibcs']
materials={int(row[0]):(complex(float(row[1]),float(row[2])),complex(float(row[3]),float(row[4])))
           for row in snapshot['dielectrics']}
loops={}
media=set()
for seg in snapshot['segments']:
    typ=int(seg['seg_type']);props=list(map(int,seg['properties']));pairs=seg['point_pairs']
    assert typ in (3,4) and typ not in loops and props[2]==0 and props[4]==0
    media.add(props[3])
    vertices=np.array([(v['x1'],v['y1']) for v in pairs])
    end=np.array([(v['x2'],v['y2']) for v in pairs])
    assert np.array_equal(end,np.roll(vertices,-1,axis=0))
    area=np.sum(vertices[:,0]*end[:,1]-end[:,0]*vertices[:,1])
    assert area!=0
    loops[typ]=vertices if area>0 else vertices[::-1]
assert len(media)==1
eps,mu=materials[media.pop()]
parse=perf_counter()-t0
angles=np.arange(0.,360.,360/a.angles)
name=a.geometry.stem.split('_auto')[0]
cfg=dict(name=name,outer_ccw=loops[3].tolist(),core_ccw=loops[4].tolist(),
         eps_r=[eps.real,eps.imag],mu_r=[mu.real,mu.imag],frequency_ghz=a.frequency_ghz,angles_deg=angles.tolist())
with tempfile.TemporaryDirectory() as tmp:
    # Exercise precisely the previously frozen selector. Charge this input adapter
    # and its intermediate diagnostic archive to the measured complete run.
    temp=Path(tmp)/'parsed.json';temp.write_text(json.dumps(cfg))
    path=here/'adaptive_run.py';old=sys.argv
    try:
        sys.argv=[str(path),str(temp),str(a.out/'selection'),'--target',str(a.target),'--angles',str(a.angles)]
        trial=runpy.run_path(str(path),run_name='__main__')
    finally:sys.argv=old
record=trial['output']
assert record['accepted'] and record['status']=='stable'
labels={'VV':'TE','HH':'TM'}
scale=4*(2*np.pi*a.frequency_ghz*1.e9/coated.C0)
te=perf_counter()
channels={ch:[dict(theta_scat_deg=float(angle),frequency_ghz=a.frequency_ghz,
                   rcs_linear=float(abs(b)**2/scale),rcs_amp_real=float(b.real),rcs_amp_imag=float(b.imag))
              for angle,b in zip(angles,trial['fields'][pol])] for ch,pol in labels.items()}
result=dict(solver='experimental_coated_nystrom',scattering_mode='monostatic',
            polarizations=['VV','HH'],polarization_mapping=labels,samples=channels['VV'],
            co_solved_samples=channels,rcs_linear_quantity='sigma_2d',rcs_log_unit='dBke',
            metadata=dict(method='Experimental scalar coated Nyström',convergence_evidence='successive complex-field stability',
                research_prototype=True,requested_field_change_target=a.target,estimated_system_refinements=len(record['levels'])))
dest=a.out/'candidate.grim'
export_solver_result(result,str(dest),source_path=str(a.geometry.name),history='Research experiment in coated Nyström')
dt_export=perf_counter()-te
wall=perf_counter()-t0
peak=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024
with np.load(dest) as frame:
    assert np.array_equal(frame['azimuths'],angles) and np.array_equal(frame['frequencies'],[a.frequency_ghz])
    assert list(frame['polarizations'])==list(labels)
    for j,pol in enumerate(labels.values()):
        assert np.array_equal(frame['rcs_complex'][:,0,0,j],trial['fields'][pol])
# Offline comparisons read the independently materialized JSON and inner-run fields.
control_path=a.reference_fixture if a.reference_fixture is not None else here.parent/'fixtures'/(name+'.json')
control=json.loads(control_path.read_text())
assert all(np.array_equal(control[k],cfg[k]) for k in ('outer_ccw','core_ccw','eps_r','mu_r','frequency_ghz'))
tag='1e-3' if a.target==1.e-3 else '1e-4'
base=a.reference_run if a.reference_run is not None else here/'results'/(f'{name}_{tag}'+('_360' if a.angles==360 else '')+'_r1')
other=json.loads((base/'record.json').read_text())
assert [v['unknowns'] for v in record['levels']]==[v['unknowns'] for v in other['levels']]
with np.load(base/'fields.npz') as fd:
    for i,row in enumerate(record['levels']):
        for pol in labels.values():
            assert np.array_equal(fd[f'{i}_{pol}'],trial['fields_out'][f'{i}_{pol}'])
out=dict(case=name,source=a.geometry.name,frequency_ghz=a.frequency_ghz,angles=a.angles,target=a.target,
         file_to_grim_s=wall,parse_and_convert_geo_s=parse,selector_s=record['wall'],
         prepare_and_write_grim_s=dt_export,adapter_and_diagnostic_io_s=wall-parse-record['wall']-dt_export,
         peak_mib=peak,all_levels_bit_equal_to_inner=True,serialized_fields_bit_equal=True,geometry_material_identical=True,
         levels=len(record['levels']),output_bytes=dest.stat().st_size)
(a.out/'native.json').write_text(json.dumps(out,indent=2)+'\n')
print(out,flush=True)
