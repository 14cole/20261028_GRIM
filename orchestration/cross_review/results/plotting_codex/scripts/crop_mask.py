"""crop_mask.py CHECKOUT: one target in the scene, one of the same strength outside it. The scene is entered smaller and smaller, and the mask holds the whole plot. What does Include keep of the outer target, and what if the samples are fitted also then?"""
import sys
from pathlib import Path
TREE = Path(sys.argv[1]).resolve(); sys.path[:0] = [str(TREE), str(TREE/'tools/GHOST')]
import numpy as np
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.isar import masking
from GRIM_Backend.plotting.modes.isar_mode import form_isar
C = 299_792_458.; az, f = np.linspace(-6, 6, 81), np.linspace(9e9, 11e9, 101); a = np.deg2rad(az)[:, None]
echo = lambda x, y: np.exp(-4j*np.pi*f/C*(x*np.sin(a)+y*np.cos(a))); near, far = echo(.2, .1), echo(1.0, .6); grid = lambda z: RcsGrid(az, np.zeros(1), f/1e9, ['HH'], z[:, None, :, None].astype(np.complex64), units=dict(azimuth='deg', elevation='deg', frequency='GHz'))
inner = np.s_[12:-12, 15:-15]; level = lambda z: 20*np.log10(np.sqrt(np.mean(abs(z[inner])**2))+1e-9)
part = lambda z, one: 20*np.log10(abs(np.vdot(one[inner], z[inner]))/np.vdot(one[inner], one[inner]).real+1e-9)
for mode in ('coherent', 'composite'):
    for half in (None, (1.5, 1.5), (.6, .6), (.4, .4)):
        both = grid(near+far); options = {} if half is None else dict(scene_half_extent_m=half)
        band, = form_isar(both, aperture_mode=mode, retain_complex=mode == 'coherent', **options)[0]
        source = masking.image_from_band(band, dict(dataset=both, pol_idx=0, elevation_deg=0., window_name='Hanning', unit_name='m', freq_hz=f)); x, y = source.x, source.y; step = x[1]-x[0]
        around = np.array([[x[0]-step, y[0]-step], [x[-1]+step, y[0]-step], [x[-1]+step, y[-1]+step], [x[0]-step, y[-1]+step]])
        said = []
        for fitted in (False, True):
            if fitted:                       # the mask leaves out one corner cell, so that GRIM fits
                around = np.array([[x[1]+step/2, y[0]-step], [x[-1]+step, y[0]-step], [x[-1]+step, y[-1]+step], [x[0]-step, y[-1]+step], [x[0]-step, y[1]+step/2]])
            (_, include), (_, exclude) = masking._cut_results(source, around, name='cut'); kept = include.rcs[:, 0, :, 0]
            said.append(f'inner target {part(kept, near):6.2f}, outer {part(kept, far):7.2f} dB')
        print(f'{mode:9s} scene {"what the samples support" if half is None else half}: plot to {x[-1]:.2f} by {y[-1]:.2f} m; Include with the whole plot in the mask: {said[0]}   | the same mask less one corner cell: {said[1]}')
