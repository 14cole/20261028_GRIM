"""UPD-004: impedance exports with the default options that work on main and fail, or take ten times as long, here."""
import inspect, pathlib, sys, tempfile, time, warnings
from types import SimpleNamespace
warnings.filterwarnings('ignore')
from ibc.compute import INCH_TO_M, ConstantMaterial, LoadedLayer, UncertaintyConfig, make_frequency_sweep
from ibc.ui import ImpedanceGui

gui = SimpleNamespace(_stats=lambda values: ImpedanceGui._stats(None, values))
if hasattr(ImpedanceGui, '_widest_band'):
    gui._widest_band = ImpedanceGui._widest_band
else:
    gui._max_contiguous_bandwidth = lambda *a: ImpedanceGui._max_contiguous_bandwidth(gui, *a)
gui._summarize_frequency_run = lambda *a: ImpedanceGui._summarize_frequency_run(gui, *a)
export = ImpedanceGui._compute_frequency_mode
options = {'refine_rows': True} if 'refine_rows' in inspect.signature(export).parameters else {}
target = pathlib.Path(tempfile.mkdtemp()) / 'out.csv'


def run(name, layers, tolerances, sweep):
    stack = [LoadedLayer(t * INCH_TO_M, False, 0., ConstantMaterial(complex(eps), complex(mu)), None) for eps, mu, t in layers]
    frequencies, start = make_frequency_sweep(*sweep), time.process_time()
    target.unlink(missing_ok=True)
    try:
        rows, _text = export(gui, target, stack, 'pec', UncertaintyConfig(any(tolerances), *tolerances), frequencies, 'te', **options)
        result = f'{rows} rows'
    except Exception as error:
        result = f'FAILED, file written: {target.exists()}. {error}'
    print(f'{name}: {len(frequencies)} rows asked for, {result}, {time.process_time() - start:.1f} s of computing', flush=True)


for two in ([(3.5, 1, .09), (2.1, 1, .125)], [(4.4, 1, .125), (3., 1, .125)], [(6., 1, .06), (2.2, 1, .06)],
            [(10., 1, .06), (2.94, 1, .03)], [(2.2, 1, .2), (10., 1, .1)]):
    run(f'two lossless layers {[layer[0] for layer in two]}, tolerances 2/3/0 %', two, (2., 3., 0.), (2, 18, .5))
for step in (.0003, .00025, .0002):
    run(f'smooth lossy absorber, step {step} GHz', [(8 - 2j, 1.5 - .5j, .09)], (0., 0., 0.), (2, 18, step))
run('four low-loss layers, tolerances 5/5/5 %',
    [(2.2 - .002j, 1, .35), (3.5 - .007j, 1, .35), (2.2 - .002j, 1, .35), (4. - .01j, 1, .35)], (5., 5., 5.), (2, 18, .5))
sys.stdout.flush()
