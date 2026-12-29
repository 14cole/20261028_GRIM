from compare import *
from ghost_backend.twod.preparation import preparation_scope,sweep_mesh_scope
from contextlib import nullcontext
f=[1.+.01*i for i in range(5)]
inputs=dict(geometry_snapshot=build_geometry_snapshot(*parse_geometry(geo(models['random9'],-80))),
            elevations_deg=inc.tolist(),geometry_units='meters',material_base_dir='.',mesh_reference_ghz=max(f))
def measure(label,shared):
    t=time.perf_counter()
    with (preparation_scope() if shared else nullcontext()),(sweep_mesh_scope(f) if shared else nullcontext()):
        r=[mono(**inputs,frequencies_ghz=[freq]) for freq in f]
    print(label,'seconds',time.perf_counter()-t)
    save(label,r)
    return np.stack([field(sol,p) for sol in r for p in ['VV','HH']])
measure('warm',False)
ref=None
for i,shared in enumerate([False,True,True,False]):
    v=measure('preparation'+str(i),shared)
    if ref is None: ref=v
    print('peak difference',abs(v-ref).max()/abs(ref).max())
