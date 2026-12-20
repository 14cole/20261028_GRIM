from pathlib import Path
import subprocess,sys,shutil
src=Path(__file__).resolve().parent
dest=Path(sys.argv[1])/'ghost_backend/twod'
lib=dest/'assembly'
path=dest/'operators.py'
s=path.read_text()
assert s.count('def blocks(pick, x0, y0, weights, acute=False):')==1
idx=s.index('        diff = (origin[pick,')
s=s[:idx]+'''        if not acute:
            from ghost_backend.twod.assembly.near_research import rule
            s, k = rule(origin, d_o, d_s, normals, obs_start, src_start, x0, y0, weights,
                    compute_single_layer, compute_double_layer, obs_normal_deriv,
                    lambda dist: _near_kernel_values(k0, dist, compute_single_layer,
                                                     compute_double_layer, table))
            scale = (obs_len * src_len)[:, None, None]
            return s * scale, k * scale
'''+s[idx:]
start=s.index('    diff = obs_pts',s.index('def _integrate_linear_pairs_box_sk_batched('))
stop=s.index('    dist_safe = ',start)
s=s[:start]+'''    from ghost_backend.twod.assembly.near_research import fixed
    dist, dot = fixed(obs_pts, src_pts, normals)
'''+s[stop:]
old='''np.sum(
                diff * normals[:, None, None, :], axis=3
            ) / dist_safe'''
assert s.count(old)==2
s=s.replace(old,'dot / dist_safe')
tmp=path.with_suffix('.mod')
tmp.write_bytes(s.replace('\n','\r\n').encode())
tmp.replace(path)
shutil.copyfile(src/'near_research.py',lib/'near_research.py')
subprocess.run(['gcc','-O3','-std=c99','-ffp-contract=off','-fno-math-errno','-fPIC','-shared',
                str(src/'near.c'),'-o',str(lib/'near_arithmetic.so'),'-lm'],check=True)
