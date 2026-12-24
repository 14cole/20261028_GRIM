"""UPD-003: inverse design of stacks with many highly conductive layers. main gives a score, this update an error."""
import warnings
warnings.filterwarnings('ignore')
import numpy as np
from ibc.compute import LayerConfig, UncertaintyConfig
from ibc.design_search import InverseSearchRequest, run_inverse_search, score_inverse_candidate
from ibc.inverse_grid import DesignGrid

COMMON = dict(anisotropic=False, file_0deg='', file_90deg='', polarization_deg=0.)


def solid(eps, inches, choices=1):
    varied = dict(inv_t_min_in=inches, inv_t_max_in=inches + .002, inv_t_accuracy_in=.001) if choices > 1 else {}
    return dict(COMMON, thickness_in=inches, material_source='constant', constant_eps_real=eps.real, constant_eps_imag=eps.imag, **varied)


def statistics(values):
    values = np.asarray(values, float)
    return float(values.mean()), float(values.min()), float(values.max())


def score(*args, **named):
    return score_inverse_candidate(*args, stop_requested=lambda: False, statistics=statistics, **named)


repeated = {'1 ohm sheet': dict(COMMON, thickness_in=0., is_sheet=True, sheet_resistance=1.),
            '50 ohm sheet': dict(COMMON, thickness_in=0., is_sheet=True, sheet_resistance=50.),
            'foil, eps 1-1e8j, 0.7 mil': solid(1 - 1e8j, .0007)}
for name, layer in repeated.items():
    for pairs in (20, 60, 80, 400):
        layers = [LayerConfig(**row) for row in [solid(4 - .1j, .03, 2), *[layer, solid(3 - .05j, .03)] * pairs]]
        request = InverseSearchRequest(layers, [4., 10., 16.], [0.], 'te', UncertaintyConfig(False, 0, 0, 0),
                                       'Worst-corner mean PEC reflection |Γ| (dB)', None, DesignGrid(layers), 3, 'x', 0., 0., True, -10., None)
        try:
            found = run_inverse_search(request, stop_requested=lambda: False, progress=lambda *a: None, score_candidate=score)[0]
            print(f'{name}, {len(layers)} layers: best score {found[0][0].score_db:.4f} dB', flush=True)
        except Exception as error:
            print(f'{name}, {len(layers)} layers: {type(error).__name__}: {error}', flush=True)
