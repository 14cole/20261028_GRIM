"""The corner estimate against an exact solution, every degree within 25 deg of the bisector, for several angles and face widths.

UPD-013 states about 2 dB for faces of 3 to 10 wavelengths, up to 5 deg off square and 25 deg off the bisector.
"""
import os
import sys
sys.path[:0] = [os.environ['TREE'], os.environ['TREE'] + '/tools/GHOST']
import numpy as np
from corner_2d import Strip, face
from ghost_backend.assembly import fields
C0 = 299792458.
LAM = C0 / 10e9
K = 2 * np.pi / LAM
offsets = np.arange(-25., 26.)
db = lambda x: 20 * np.log10(np.abs(x))
for angle, width in ((85, 3), (85, 5), (87, 10), (85, 8), (85, 10), (95, 10), (92, 20)):
    a = np.radians(angle)
    one, two = width * LAM * np.array([1., 0]), width * LAM * np.array([np.cos(a), np.sin(a)])
    n1, n2 = np.array([0, 1.]), np.array([np.sin(a), -np.cos(a)])
    at = a / 2 + np.radians(offsets)
    looks = np.column_stack([np.cos(at), np.sin(at)])
    exact = Strip([one, np.zeros(2), two], LAM).field(looks)
    faces = face(np.zeros(2), one, K, looks, n1) + face(np.zeros(2), two, K, looks, n2)
    length = 2 * LAM
    told = fields.corner_amplitude(np.array([[0, 0, -length / 2], [0, 0, length / 2]]), np.append(n1, 0.), np.append(n2, 0.), width * LAM,
                                   np.column_stack([looks, 0 * at]), 10.)
    text = []
    for name, truth, key in (('VV', exact[0], 'F_vv'), ('HH', exact[1], 'F_hh')):
        off = np.abs(db(told[key] + faces * length) - db(truth * length))
        text.append(f'{name} worst {off.max():4.1f} dB, {100 * np.mean(off > 2):3.0f}% of looks over 2 dB')
    print(f'{angle} deg, {width:2d} wavelengths, width x sin(2 x error) = {width * abs(np.sin(2 * np.radians(angle - 90))):.2f}: ' + '; '.join(text)
          + f'; warning: {told.get("warning")}', flush=True)
