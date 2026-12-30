"""kept_signs.py CHECKOUT: does a dataset keep its time sign and its range law through every operation on one file, whichever field names them?
Each line: the operation, and what the result declares if the source declares it in the field above. 'lost' = nothing is declared any more; a wrong sign is named."""
import sys
sys.dont_write_bytecode = True; tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.datasets import transforms as T
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.phase_conventions import declared_range_phase_sign, declared_time_sign
az, f = np.arange(0., 20.1, 1.), np.linspace(8., 12., 21); r = 1.3
field = np.exp(-2j*2*np.pi*r*np.cos(np.deg2rad(az))[:, None]*f*1e9/299792458.)[:, None, :, None]
def grid(extra, first=0.): return RcsGrid(az+first, [0.], f, ['VV'], field, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(extra))
first = lambda out: out[0] if isinstance(out, (tuple, list)) else out
steps = {'duplicate': T.duplicate_dataset, 'phase sign': T.flip_phase, 'crop': lambda g: T.crop_dataset(g, azimuth_range=(2, 15)), 'regrid': lambda g: T.regrid_axis(g, 'azimuth', start=0., stop=20., step=.5), 'shift azimuth': lambda g: T.shift_dataset(g, azimuth_degrees=5.),
 'shift elevation': lambda g: T.shift_dataset(g, elevation_degrees=1.), 'shift phase': lambda g: T.shift_dataset(g, phase_degrees=30.), 'wrap phase': lambda g: T.wrap_phase(g, '0_360'), 'offset': lambda g: T.offset_db(g, 3.), 'decimate, field': lambda g: T.decimate_axis(g, axis='azimuth', factor=2, mode='coherent'),
 'time gate': lambda g: T.time_gate(g, start_m=-.2, stop_m=.2), 'move phase center': lambda g: T.translate_phase_center(g, x_m=.2, y_m=0., z_m=0.), 'mirror': lambda g: g.mirror_about_azimuth(10.), 'wrap azimuth': lambda g: g.wrap_azimuth('-180_180'), 'round axes': lambda g: g.round_axes(3),
 'axis units': lambda g: g.convert_axis_units(azimuth='rad'), 'coherent +': lambda g: g.coherent_add(g), 'coherent -': lambda g: g.coherent_subtract(g), 'overlap, field mean': lambda g: RcsGrid.stitch_many(g, g, policy='coherent-mean'), 'overlap, first': lambda g: RcsGrid.stitch_many(g, g, policy='priority-first'),
 'join': lambda g: RcsGrid.join_many(g, T.shift_dataset(g, azimuth_degrees=30.)), 'common looks': lambda g: RcsGrid.overlap_many(g, g), 'divide': lambda g: T.coherent_divide(g, g)}
fields = {'time_convention': dict(time_convention='exp(+jwt)', range_phase_convention='S~exp(-j*2*k*R)'), 'phase_reference': dict(phase_reference='body origin; exp(+jwt); S~exp(-j*2*k*R)'), 'amplitude_convention': dict(amplitude_convention='S; exp(+jwt); S~exp(-j*2*k*R)')}
says = lambda g: (declared_time_sign(g), declared_range_phase_sign(g)); print(tree.rsplit('/', 1)[-1])
for key, extra in fields.items():
    before = says(grid(extra)); lost = []; print(f'-- in {key}: declares {before}')
    for name, step in steps.items():
        try: after = says(first(step(grid(extra))))
        except Exception as e: after = f'{type(e).__name__}: {str(e)[:90]}'
        if after != before: lost.append(f'     {name}: {after}')
    print('\n'.join(lost) or '     every operation keeps both')
