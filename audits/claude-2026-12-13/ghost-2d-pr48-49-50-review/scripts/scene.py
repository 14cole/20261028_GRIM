"""Scene description shared by GHOST (geometry text) and the FEM reference."""
import numpy as np
def ghost_text(bodies, sheets, ys, n=16, ns=None, reverse_sheets=False):
    ns = ns or 2*n; lines = ['Title: scene']; touch = sorted({v for s in sheets for v in s[:2]})
    for i, (x0, x1, y0, y1, eps, mu) in enumerate(bodies):
        pts = [(x0, y0), (x0, y1), (x1, y1), (x1, y0)]; out = []
        for p, q in zip(pts, pts[1:] + pts[:1]):
            cut = [(p[0], ys)] if (p[0] == q[0] and p[0] in touch and min(p[1], q[1]) < ys < max(p[1], q[1])) else []
            chain = [p] + cut + [q]
            out += ['%.12g %.12g %.12g %.12g' % (*a, *b) for a, b in zip(chain[:-1], chain[1:])]
        lines += ['Segment: body%d 3' % i, 'properties: 3 %d 0 %d 0' % (n, i + 1)] + out + ['']
    for i, (xa, xb, zs) in enumerate(sheets):
        if reverse_sheets: xa, xb = xb, xa
        lines += ['Segment: card%d 1' % i, 'properties: 1 %d %d 0 0' % (ns, 10 + i), '%.12g %.12g %.12g %.12g' % (xa, ys, xb, ys), '']
    lines += ['IBCS_Resistances:'] + [('%d linear %.12g %.12g %.12g %.12g' % (10 + i, s[2][0].real, s[2][0].imag, s[2][1].real, s[2][1].imag)) if isinstance(s[2], tuple)
                                      else '%d constant %.12g %.12g 0 0' % (10 + i, s[2].real, s[2].imag) for i, s in enumerate(sheets)]
    lines += ['', 'Dielectrics:'] + ['%d %.12g %.12g %.12g %.12g' % (i + 1, b[4].real, b[4].imag, b[5].real, b[5].imag) for i, b in enumerate(bodies)] + ['']
    return '\n'.join(lines)

def fem_sheets(sheets):
    """Convert ('linear' tuples) to callables Zs(x) for the FEM reference."""
    out = []
    for xa, xb, zs in sheets:
        if isinstance(zs, tuple):
            z0, z1 = zs; out.append((xa, xb, (lambda t, xa=xa, xb=xb, z0=z0, z1=z1: z0 + (t - xa)/(xb - xa)*(z1 - z0))))
        else: out.append((xa, xb, zs))
    return out
