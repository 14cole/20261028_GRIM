"""Two closed turns, 0..360 and -180..180, in the azimuth plots: does the curve of the second file go all the way around, as that of the first one does?

    closed_circle.py [PICTURE_FOLDER]
"""
import sys
from probe_kit import leave
from window import *

step = 10.
folder = Path(sys.argv[1]) if len(sys.argv) > 1 else None
level = lambda degrees: 10. + 4. * np.cos(np.deg2rad(3. * degrees))
grid = lambda degrees, above: RcsGrid(degrees, [0.], [9., 10.], ['VV'], np.repeat(np.sqrt(10. ** ((level(degrees) + above) / 10.))[:, None, None, None], 2, axis=2).astype(complex), units=UNITS)
files = {'0..360': np.arange(0., 361., step), '-180..180': np.arange(-180., 181., step), '0..350': np.arange(0., 360., step), '-180..170': np.arange(-180., 180., step), '-90..90': np.arange(-90., 91., step)}
window = open_window(900, 800)
for first, second in (('0..360', '-180..180'), ('-180..180', '0..360'), ('0..350', '-180..180'), ('0..350', '-180..170'), ('0..360', '-90..90')):
    window.table.setRowCount(0)
    add(window, grid(files[first], 0.), 'A'), add(window, grid(files[second], 3.), 'B')
    choose_rows(window, 0)
    window.table.setCurrentCell(0, 0, QItemSelectionModel.NoUpdate)
    choose_rows(window, 0, 1)
    pick(window.list_pol, [0]), pick(window.list_elev, [0]), pick(window.list_freq, [0]), window.list_az.selectAll()
    settle(window)
    for mode in ('azimuth_rect', 'azimuth_polar'):
        getattr(window, '_plot_' + mode)()
        settle(window, .3)
        for line in window.plot_figure.axes[0].lines:
            name = str(line.get_label())[:1]
            if name in 'AB' and len(line.get_xdata()) > 2:
                x = np.asarray(line.get_xdata(), float) * (180. / np.pi if mode == 'azimuth_polar' else 1.)
                drawn = np.isfinite(x) & np.isfinite(np.asarray(line.get_ydata(), float))
                steps = sum(drawn[k] and drawn[k + 1] for k in range(len(x) - 1))
                print(f'{mode}: A {first}, B {second} | {name}: from {np.nanmin(x):g} to {np.nanmax(x):g}, {steps} of {int(360 / step)} steps of the circle are drawn', flush=True)
        if folder and mode == 'azimuth_polar' and (first, second) == ('0..360', '-180..180'):
            folder.mkdir(exist_ok=True)
            window.plot_figure.savefig(folder / 'polar.png', dpi=110)
leave(0)
