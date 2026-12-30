"""joined_signs.py CHECKOUT: Join and Overlap of two files that hold different looks (or bands) of one target, the first written with exp(+jwt) and the second with exp(-jwt).
Do they say anything, which sign does the result declare, and where does Azimuth vs. Downrange show the target, 1.3 m from the center, in the looks of each file?"""
import sys
import warnings

warnings.simplefilter('ignore')
sys.dont_write_bytecode = True
tree = sys.argv[1]
sys.path[:0] = [tree, tree + '/tools/GHOST']
import numpy as np

from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.modes.az_vs_range_mode import prepare_azimuth_range
from GRIM_Backend.plotting.requests import PlotPlan, PlotRequest

LOOKS, BAND, PLACE = np.arange(0., 20.1, .5), np.arange(8., 12.001, .05), 1.3


def file(looks, band, sign, key):
    """What this file holds: the target's field with the phase that its sign asks for."""
    field = np.exp(sign * 1j * 4 * np.pi * PLACE * np.outer(np.ones(len(looks)), band) * 1e9 / 299792458.)[:, None, :, None]
    text = {1: 'exp(+jwt)', -1: 'exp(-jwt)'}[sign]
    return RcsGrid(looks, [0.], band, ['VV'], field, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'),
                   extra={key: text if key == 'time_convention' else 'body origin; ' + text})


def places(grid):
    """The place of the strongest return in the first and in the last look."""
    plan = PlotPlan('a', grid, (range(len(grid.azimuths)), [0], range(len(grid.frequencies)), [0]))
    made = prepare_azimuth_range(PlotRequest('az_vs_range', grid, (plan,), options=dict(window='Hanning', unit_name='m', unit_scale=1.))).items[0]
    axis, shown = np.asarray(made['range_axis']), np.asarray(made['display'])
    shown = shown if shown.shape[1] == len(axis) else shown.T
    return [round(float(axis[np.nanargmax(row)]), 2) for row in (shown[0], shown[-1])]


print(tree.rstrip('/').rsplit('/', 1)[-1])
for key in ('time_convention', 'phase_reference', 'amplitude_convention'):
    print('--', key)
    one, two = file(LOOKS[LOOKS < 10], BAND, 1, key), file(LOOKS[LOOKS >= 10], BAND, -1, key)
    low, high = file(LOOKS, BAND[BAND < 10], 1, key), file(LOOKS, BAND[BAND >= 10], -1, key)
    print('   one file alone, + and -:', places(one), places(two))
    for name, first, second in (('looks', one, two), ('bands', low, high)):
        for way, call in (('Join', lambda: RcsGrid.join_many(first, second)), ('Overlap, first', lambda: RcsGrid.stitch_many(first, second, policy='priority-first')),
                          ('Overlap, power mean', lambda: RcsGrid.stitch_many(first, second, policy='power-mean'))):
            try:
                out = call()
            except Exception as error:
                print(f'   {name}: {way:20s} refused: {str(error)[:140]}')
                continue
            out = out[0] if isinstance(out, tuple) else out
            says = {k: v for k, v in (out.extra or {}).items() if k in ('time_convention', 'phase_reference', 'amplitude_convention')}
            told = ' | '.join(x.strip() for x in str(out.history or '').replace('\n', ' | ').split(' | ') if 'onvention' in x or 'sign' in x)
            try:
                at = places(out)
            except Exception as error:
                at = 'no plot: ' + str(error)[:100]
            print(f'   {name}: {way:20s} first and last look at {at}; declares {says}; history: {told[:160] or "nothing on it"}')
