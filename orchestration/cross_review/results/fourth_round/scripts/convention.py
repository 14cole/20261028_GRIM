"""convention.py: one target at (+0.40, +0.70) m, samples under exp(-j*omega*t), written with j and with i. Where does ISAR put it?"""
import sys; sys.argv = ['x', 'a', 'b', 'none']
from ghost import *
from GRIM_Backend.datasets.phase_conventions import declared_time_sign
az = np.round(np.arange(-10, 10.01, .25), 6); f = np.round(np.arange(9, 11.0001, .04), 9); F = np.conj(field_canon([(.4, .7, 0., 0.)], az, f))
for text in ('exp(-jwt)', 'exp(-iwt)', 'exp(-i*omega*t)', '-jwt', '-iwt'):
    d = grid(az, 0., f, F); d.units = dict(d.units or {}); d.extra = dict(d.extra or {}, time_convention=text); d.units.pop('time_convention', None)
    img, band = mask_image(d, aperture_mode='coherent'); m = np.asarray(band['magnitude']); i, j = np.unravel_index(np.argmax(m), m.shape)
    print(f"{text:18s} read as {declared_time_sign(d)}; strongest at ({band['x_range'][i]:+.2f}, {band['y_range'][j]:+.2f}) m", flush=True)
