"""One file with rounded frequencies on the ISAR page: status of ISAR image and of Az vs Range."""
import sys, warnings, numpy as np; warnings.simplefilter('ignore')
from ppt_ui import Ui
from GRIM_Backend.datasets.grid import RcsGrid
u = Ui('round'); w = u.w
def wait():
    import time; t = time.time() + .5
    u.p.pump(lambda: not getattr(w, '_ordinary_plot_pending', False) and not getattr(w, '_isar_busy', False), what='the plot')
    while time.time() < t: u.p.pump()
c = .299792458; az = np.round(np.arange(-3, 3.01, .25), 6); tf = np.linspace(8, 12, 256); f = np.round(tf, 2)
v = np.exp(-1j*4*np.pi*tf[None]/c*3.0*np.cos(np.radians(az))[:, None])
meta = dict(units=dict(azimuth='deg', elevation='deg', frequency='GHz', rcs_linear_quantity='sigma_3d', rcs_log_unit='dBsm'), extra=dict(time_convention='exp(+jwt)', phase_reference='origin'))
for name, g in (('exact', tf), ('rounded', f)): u.add(name, RcsGrid(az, [0.], g, ['VV'], v[:, None, :, None], **meta))
u.tab('Plotting'); w._activate_plot_tab('isar'); u.p.pump()
for name in ('exact', 'rounded'):
    u.select(name); u.choose(az='all', el=[0.], f='all', pol=['VV'])
    for mode in ('isar_image', 'az_vs_range'):
        u.draw(mode, 'isar'); wait(); print(name, mode, '|', w.status.currentMessage()[:700].replace('\n', ' '))
