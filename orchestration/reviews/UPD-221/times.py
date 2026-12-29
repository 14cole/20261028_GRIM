"""times.py CHECKOUT: seconds and peak memory for tolerance runs of FREDDY's pages on larger setups, one process each."""
import sys, time, os, subprocess, pathlib
tree = sys.argv[1]
CASES = ('off-angle', 'off-angle long', 'impedance', 'impedance long', 'inverse shared', 'inverse layers', 'inverse layers wide', 'mix', 'verify')
if len(sys.argv) == 2 or sys.argv[2] == 'last':
    for name in CASES[5:] if len(sys.argv) > 2 else CASES:
        out = subprocess.run([sys.executable, '-W', 'ignore', __file__, tree, name], capture_output=True, text=True, timeout=600); print(pathlib.Path(tree).name, (out.stdout.strip() or out.stderr.strip()[-300:]), flush=True)
    raise SystemExit
name = sys.argv[2]; os.environ['QT_QPA_PLATFORM'] = 'offscreen'; sys.path.insert(0, tree + '/tools/FREDDY')
import resource, numpy as np
from unittest.mock import patch
from ibc import design_search, robust_design
from ibc.compute import ConstantMaterial, LayerConfig, LoadedLayer, MaterialTable, UncertaintyConfig
from ibc.design_search import InverseSearchRequest, MixSearchRequest, run_inverse_search, run_mix_search
from ibc.inverse_grid import DesignGrid
from ibc.ui_options import INVERSE_SCORE_ROBUST, INVERSE_SCORE_WHOLE_BAND, MIX_PERFORMANCE_SPEC_BY_LABEL, MIX_SCORE_MODE_OPTIONS
from ibc.uncertainty import impedance_envelope
ON, OFF = UncertaintyConfig(True, 10, 5, 5), UncertaintyConfig(False, 0, 0, 0)
sheet = lambda r: LoadedLayer(0., False, 0., None, None, True, r); slab = lambda mm, e, m=1.: LoadedLayer(mm/1e3, False, 0., ConstantMaterial(complex(e), complex(m)), None)
stack = [sheet(700.), slab(4, 1.1-.01j), sheet(377.), slab(4, 1.1-.01j), sheet(200.), slab(3, 3-.1j, 1.5-.2j)]
def layer(t, e, lo=None, hi=None, step=.01, **tol): return LayerConfig(t, False, '', '', 0., material_source='constant', inv_t_min_in=lo or t, inv_t_max_in=hi or t, inv_t_accuracy_in=step, constant_eps_real=e.real, constant_eps_imag=e.imag, constant_mu_real=1., constant_mu_imag=0., tolerances={k: {'bound': b} for k, b in tol.items()})
def ohms(r, lo=None, hi=None, step=50., **tol): return LayerConfig(0., False, '', '', 0., is_sheet=True, sheet_resistance=r, inv_rs_min=lo or r, inv_rs_max=hi or r, inv_rs_accuracy=step, tolerances={k: {'bound': b} for k, b in tol.items()})
def inverse(mode, spread, tol, F, A, pol):
    T = dict(thickness=5., eps_real=5., eps_imag=10.) if tol else {}; S = dict(sheet_resistance=10.) if tol else {}
    a, b, c = (200., .05, .03) if tol else (50., .02, .02)     # with a tolerance for each layer a design takes far longer: fewer of them
    specs = [ohms(700, 500, 900, a, **S), layer(.16, 1.1-.01j, .10, .20, b, **T), ohms(377, 250, 500, a, **S), layer(.16, 1.1-.01j, .10, .20, b, **T), layer(.12, 3-.1j, .08, .14, c, **T)]; grid = DesignGrid(specs)
    (listed, message, _f, _s), done = run_inverse_search(InverseSearchRequest(specs, F, A, pol, spread, mode, None, grid, 10, 'band', A[0], A[-1], -12., None), stop_requested=lambda: False, progress=lambda *_: None); return specs, listed, f'{grid.total} designs'
t0 = time.time(); more = ''
if name.startswith('off-angle'):
    from ibc.ui import ImpedanceGui
    gui = ImpedanceGui.__new__(ImpedanceGui); F, A = (np.linspace(2, 18, 161), np.linspace(0, 80, 81)) if name == 'off-angle' else (np.linspace(2, 18, 641), np.linspace(0, 85, 171)); t0 = time.time()
    with patch.object(ImpedanceGui, '_summarize_angle_run', return_value=''): gui._compute_angle_mode(stack, ON, A.tolist(), F.tolist(), 'te')
elif name.startswith('impedance'): impedance_envelope(np.linspace(2, 18, 401 if name == 'impedance' else 4001).tolist(), stack, 'pec', ON)
elif name == 'inverse shared': more = inverse(INVERSE_SCORE_WHOLE_BAND, ON, False, np.linspace(6, 18, 25).tolist(), [0., 30., 60.], 'both')[2]
elif name == 'inverse layers': more = inverse(INVERSE_SCORE_ROBUST, OFF, True, np.linspace(6, 18, 13).tolist(), [0., 30.], 'te')[2]
elif name == 'inverse layers wide': more = inverse(INVERSE_SCORE_ROBUST, OFF, True, np.linspace(4, 18, 57).tolist(), [0., 30., 60.], 'both')[2]
elif name == 'mix':
    table = MaterialTable([1., 20.], [4-.3j]*2, [1.5-.2j]*2); s = MIX_PERFORMANCE_SPEC_BY_LABEL[next(iter(MIX_PERFORMANCE_SPEC_BY_LABEL))]
    run_mix_search(MixSearchRequest(uncertainty_cfg=ON, comp_snapshot=[dict(file=n, parts=1., density=0.) for n in 'ab'], target_freqs=np.linspace(6, 18, 121).tolist(), rule_norm='bruggeman', property_mode=False, performance_mode=True, target=None, thickness_in=.12, score_mode=MIX_SCORE_MODE_OPTIONS[0], search_seed=1, performance_config={**s, 'target': -10., 'angles': [0., 30., 60.], 'wave_pol': 'te'}, lower=[0., 0.], upper=[1., 1.], max_evals=60, top_n=10, refine=False), read_table=lambda _p: table)
else:
    specs, listed, more = inverse(INVERSE_SCORE_WHOLE_BAND, ON, False, np.linspace(6, 18, 13).tolist(), [0., 30.], 'te'); t0 = time.time(); robust_design.verify_candidates(specs, listed, np.linspace(6, 18, 13).tolist(), [0., 30.], 'te', ON, -12., dict(samples=256, seed=1, repeats=2, levels=3), continuous=True)
print(f'{name:20s} {time.time()-t0:7.1f} s, {resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/1024:5.0f} MB {more}'); sys.stdout.flush(); os._exit(0)
