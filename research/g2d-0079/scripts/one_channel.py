"""one_channel.py SPEC POL OUT: stock Dense for one channel per process, when both do not fit in memory. Normal admission stays on."""
import sys,json
path,pol,out=sys.argv[1:4];sys.argv=['x',path,'dense','x'];import solve,numpy as np,resource
spec=json.load(open(path));scene=solve.build(spec)
with solve.execution_scope(solve.options('dense',4,13.,spec.get('degree',1)),limit_blas=True),solve.compact_samples():
    r=solve.solver.solve_monostatic_rcs_2d_single_polarization(scene,[spec['ghz']],list(np.arange(361.)),pol,geometry_units=solve.UNITS['units'],material_base_dir=solve.UNITS['path'],strict_quality_gate=True,compute_condition_number=True)
y=np.array([complex(x['rcs_amp_real'],x['rcs_amp_imag']) for x in r['samples']]);np.save(out+'.npy',y);m=r['metadata']
print(json.dumps(dict(pol=pol,label=r['samples'][0].get('polarization'),n=m['dense_largest_system'],backend=m['linear_backend'],condition=m['condition_est_max'],residual=m['residual_norm_max'],peak_MiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss//1024)))
