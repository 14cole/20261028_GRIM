"""PIO export in the window: message, script comment, and where the target lies in the image of the file loaded again."""
import sys
from plot_gui import *
import plot_kit as kit
F = p.work/'files'; F.mkdir(exist_ok=True)
f = np.round(np.arange(8, 12.0001, .1), 9); az = np.arange(-10, 10.01, .5); V = np.conj(kit.field([(.0, .3, 0, 0.)], az, f))
for name, extra in (('conv', {'time_convention': 'exp(-jwt)'}), ('ref', {'phase_reference': 'model origin; exp(-jwt)'})):
    g = kit.grid(az, f, V, extra=extra); path = F/f'{name}.grim'; g.save(str(path)); r = load(path); rows(*r); pick()
    w._show_isar_workspace(); choose(w.combo_isar_units, 'm'); w._plot_isar_image(composite=False); wait()
    def peak():
        m = [c for c in w.plot_ax.collections if hasattr(c, 'get_array') and c.get_array() is not None and np.size(c.get_array()) > 100] + list(w.plot_ax.images); q = m[0]
        z = np.ma.filled(np.ma.asarray(q.get_array(), float), np.nan)
        if hasattr(q, 'get_coordinates'):
            xy = np.asarray(q.get_coordinates()); z = z.reshape(xy.shape[0]-1, xy.shape[1]-1); j, i = np.unravel_index(np.nanargmax(z), z.shape); c = xy[j:j+2, i:i+2].mean(axis=(0, 1)); return np.round(c, 2), round(float(np.nanmax(z)), 2)
        ex = q.get_extent(); z = z.reshape(np.shape(q.get_array())); j, i = np.unravel_index(np.nanargmax(z), z.shape); return (round(ex[0]+(i+.5)*(ex[1]-ex[0])/z.shape[1], 2), round(ex[2]+(j+.5)*(ex[3]-ex[2])/z.shape[0], 2)), round(float(np.nanmax(z)), 2)
    print(name, 'original image: peak', peak())
    p.inputs.append('Double precision'); p.files.append(str(F/f'{name}.pio')); n = len(p.dialogs)
    w._export_pio_selected(); p.pump(); wait()
    print('   status:', say()[:300], '| dialogs', p.dialogs[n:], '| file', sorted(x.name for x in F.glob('*.pio')))
    r = load(F/f'{name}.pio'); rows(*r); pick(); w._plot_isar_image(composite=False); wait(); print('   image of the PIO file: peak', peak())
print('\n'.join(l for l in w.python_recorder.script.split('raise\n', 1)[-1].splitlines() if 'xport' in l).replace(str(p.work), 'WORK'))
end()
