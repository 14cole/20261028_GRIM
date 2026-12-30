"""fixed_runs.py CHECKOUT CASE GHZ [CASE GHZ ...]: a panel with a filled seam less the panel without it, both with fixed cubic meshes of the geometry's own panels, as GHOST's guide advises for very weak differences, against meshes 1.6 times finer. CASE as in seam_in_panel.py, for example D 3.02 A 2.97."""
import pathlib
there = pathlib.Path(__file__).resolve().parents[2]/'cross_review/results/codex_second_round/scripts/seam_in_panel.py'
exec(there.read_text().split("db = lambda v")[0].replace("os.path.abspath(__file__)", "str(there)"))
db=lambda v: 20*np.log10(np.maximum(np.abs(v),1e-300))
run=lambda s,order,factor: field(solve_monostatic_rcs_2d(scale_snapshot_panel_density(s,factor) if factor!=1 else s,[ghz],LOOKS,geometry_units='meters',execution_options=dict(basis_order=order,mesh_strategy='global',factorization='dense',**OPTIONS)))
for case,ghz in zip(sys.argv[2::2],map(float,sys.argv[3::2])):
    there,plain=drawn(case); t=time.time(); own=run(there,3,1)-run(plain,3,1); t=time.time()-t; body=db(run(plain,3,1)); ref=run(there,3,1.6)-run(plain,3,1.6)
    for p,name in ((0,'VV'),(1,'HH')):
        x,e=db(ref[p]),db(own[p])-db(ref[p]); near=x>x.max()-20; i=np.argmax(abs(e[near])); print(f'{case} {ghz:g} GHz {name}: difference {x.max()-body[p].max():.1f} dB against the panel, fixed cubic meshes of its own panels at most {e[near][i]:+.2f} dB off within 20 dB ({t:.1f} s for both runs)',flush=True)
