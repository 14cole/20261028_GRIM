import numpy as np
def looks_of(az, el):      # x, y (nose), z (up)
    a, e = np.radians(az), np.radians(el); d = np.stack([np.sin(a) * np.cos(e), np.cos(a) * np.cos(e), np.sin(e)], 1); v = np.stack([-np.sin(e) * np.sin(a), -np.sin(e) * np.cos(a), np.cos(e)], 1); return d, v, np.cross(v, d)
az, el = [q.ravel() for q in np.meshgrid(np.arange(0., 181.), [0., 10., 20., 30.])]; TURN = np.array([[0., 0, 1], [1, 0, 0], [0, 1, 0]])
dB = lambda F: 20 * np.log10(np.maximum(np.abs(F), 1e-9)) + 10 * np.log10(4 * np.pi)
