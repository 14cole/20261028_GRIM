"""opposite_signs.py CHECKOUT: two files of the same looks, one written with exp(+jwt) and the other with exp(-jwt). What do Coherent +, Coherent -, Join and Overlap say?
The time sign stands in one of the fields that GRIM reads. The coherent mean of two opposite signs adds a field to the conjugate of itself."""
import sys
sys.dont_write_bytecode = True; tree = sys.argv[1]; sys.path[:0] = [tree, tree+'/tools/GHOST']
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.datasets.transforms import coherent_divide
az, f = np.arange(0., 10.1, 1.), np.arange(8., 12.01, .5); r = 1.3                    # meters: one point target
field = np.exp(1j*4*np.pi*r*np.cos(np.deg2rad(az))[:, None]*f*1e9/299792458.)[:, None, :, None]
def grid(values, text, key): return RcsGrid(az, [0.], f, ['VV'], values, units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra={key: text} if text else {})
def tried(call):
    try: out = call()
    except Exception as e: return f'refused ({type(e).__name__}: {str(e)[:110]})'
    out = out[0] if isinstance(out, tuple) else out; level = 10*np.log10(np.maximum(np.asarray(out.rcs_power, float), 1e-30)); level = level[np.isfinite(level)]; told = ' | '.join(x for x in str(out.history or '').split('\n') if 'convention' in x.lower() or 'unspecified' in x.lower())
    return f'combined, {level.min():.1f} to {level.max():.1f} dB; says: {told[:170] or "nothing"}'
print(tree.rsplit('/', 1)[-1])
for key, plus, minus in (('time_convention', 'exp(+jwt)', 'exp(-jwt)'), ('phase_reference', 'body origin, exp(+jwt)', 'body origin, exp(-jwt)'), ('amplitude_convention', 'S; exp(+jwt)', 'S; exp(-jwt)')):
    a, b = grid(field, plus, key), grid(field.conj(), minus, key); print(f'-- {key}')
    print('   Coherent +          ', tried(lambda: a.coherent_add(b)))
    print('   Coherent -          ', tried(lambda: a.coherent_subtract(b)))
    print('   Coherent /          ', tried(lambda: coherent_divide(a, b)))
    for policy in ('coherent-mean', 'power-mean', 'priority-first'): print(f'   Overlap, {policy:14s}', tried(lambda: RcsGrid.stitch_many(a, b, policy=policy)))
    print('   the same sign twice  ', tried(lambda: RcsGrid.stitch_many(a, a, policy='coherent-mean')))
