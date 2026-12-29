# Copy without examining source. Override the public solve in the copy.
mkdir -p mutant/ghost_backend
cp -r ../grim/tools/GHOST/ghost_backend/twod mutant/ghost_backend/
cat >> mutant/ghost_backend/twod/solver.py <<'PY'

_baseline = solve_monostatic_rcs_2d
def solve_monostatic_rcs_2d(*args,**kwargs):
    import cmath
    result=_baseline(*args,**kwargs)
    for channel in result['co_solved_samples'].values():
        for row in channel:
            z=complex(row['rcs_amp_real'],row['rcs_amp_imag'])*cmath.exp(.02j)
            row['rcs_amp_real'],row['rcs_amp_imag']=z.real,z.imag
    return result
PY
PYTHONPATH="$PWD/mutant:$PYTHONPATH" python laws.py damage
