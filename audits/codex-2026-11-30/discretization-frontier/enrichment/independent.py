"""Composite Gauss collocation for the weighted open-screen Helmholtz equation."""
import numpy as np
from scipy import linalg, special
from numpy.polynomial import legendre as lp


def cardinal(nodes, points, inv):
    return lp.legvander(points, len(nodes)-1) @ inv


def solve(k, angles, resolution=1.0):
    p = 16
    g, _ = lp.leggauss(p)
    q, weights = lp.leggauss(48)
    inv = linalg.inv(lp.legvander(g, p-1))
    columns = cardinal(g, q, inv)
    pieces = int(np.ceil(resolution * max(8, np.pi*k/12)))
    starts = np.arange(pieces)*np.pi/pieces
    half = np.pi/(2*pieces)
    points = starts[:, None] + half*(1+g)
    t = points.ravel()
    sourceq = starts[:, None] + half*(1+q)
    s = np.empty((len(t),len(t)),complex)
    # Reuse the oversampled smooth rows, then replace each singular panel.
    for block in range(pieces):
        distance = 2*np.abs(np.sin((t[:,None]-sourceq[block])/2)*np.sin((t[:,None]+sourceq[block])/2))
        v = k*distance
        green = -0.25*special.y0(v)+0.25j*special.j0(v)
        col = green @ (columns*(half*weights)[:,None])
        u = (q+1)/2
        for i, tgt in enumerate(g):
            row = block*p+i
            # Fourth-power endpoint changes resolve the logarithmic self term.
            values = np.zeros(p,complex)
            for length in (-1-tgt,1-tgt):
                delta = length*u**4
                theta_diff = half*delta
                distance = 2*np.abs(np.sin(theta_diff/2)*np.sin(t[row]+theta_diff/2))
                v = k*distance
                green = -0.25*special.y0(v)+0.25j*special.j0(v)
                w = 2*abs(length)*half*u**3*weights
                values += (w*green) @ cardinal(g,tgt+delta,inv)
            col[row,:] = values
        s[:, block*p:(block+1)*p] = col
    inc = np.exp(1j*k*np.cos(t)[:,None]*np.cos(angles))
    density = linalg.solve(s, -inc, assume_a='gen',check_finite=False)
    interpolated = (columns @ density.reshape(pieces,p,-1)).reshape(-1, len(angles))
    incq=np.exp(1j*k*np.cos(sourceq.ravel())[:,None]*np.cos(angles))
    field=np.sum((half*weights)[None,:,None]*(incq*interpolated).reshape(pieces,len(q),-1),axis=(0,1))
    return field,len(t)
