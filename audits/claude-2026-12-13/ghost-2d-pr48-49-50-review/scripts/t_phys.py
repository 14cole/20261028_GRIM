import sys, numpy as np
from gh import run
P49 = sys.argv[1]; C0 = 299792458.
def geo(n=8, card=((-.045, 0.), (-.02, .05), (.02, .06), (.055, 0.)), zs=120-35j, m1=(3.4-.08j, 1+0j), m2=(2.2-.18j, 1.1-.015j),
        T=lambda p: p, cardrev=False, scale=1.):
    b0 = [(-.12, -.022), (-.12, .032), (-.045, .032), (-.045, 0.), (-.045, -.022)]
    b1 = [(.055, -.025), (.055, 0.), (.055, .028), (.115, .028), (.115, -.025)]
    def seg(pts, closed):
        pts = [tuple(scale*np.asarray(T(np.asarray(p, float)))) for p in pts]
        pairs = list(zip(pts, pts[1:] + (pts[:1] if closed else [])))
        if not closed: pairs = pairs[:len(pts)-1]
        return ['%.14g %.14g %.14g %.14g' % (*a, *b) for a, b in pairs]
    c = list(card)[::-1] if cardrev else list(card)
    L = ['Title: t', 'Segment: body0 3', 'properties: 3 %d 0 1 0' % n] + seg(b0, True) + ['', 'Segment: body1 3', 'properties: 3 %d 0 2 0' % n] + seg(b1, True)
    L += ['', 'Segment: card 1', 'properties: 1 %d 10 0 0' % (2*n)] + seg(c, False)
    L += ['', 'IBCS_Resistances:', '10 constant %.12g %.12g 0 0' % (zs.real, zs.imag), '', 'Dielectrics:', '1 %.12g %.12g %.12g %.12g' % (m1[0].real, m1[0].imag, m1[1].real, m1[1].imag),
          '2 %.12g %.12g %.12g %.12g' % (m2[0].real, m2[0].imag, m2[1].real, m2[1].imag), '']
    return '\n'.join(L)
arc = [(-.045, 0.)] + [(.005 + .05*np.cos(t), .05*np.sin(t)*1.2) for t in np.linspace(np.pi, 0, 13)[1:-1]] + [(.055, 0.)]
A = np.arange(0., 360., 30.) + 7.
def rel(a, b): return np.max(abs(a-b))/np.max(abs(b))
print('== reciprocity (12x12 bistatic), reversal, rotation, translation, scaling')
for name, kw in (('oblique polyline card', {}), ('curved card', dict(card=arc)), ('straight bridge', dict(card=((-.045, 0.), (.055, 0.))))):
    for n in (8,):
        r = run(P49, geo(n, **kw), 1., A, obs=A)
        line = ['%-22s n=%-2d dofs %-5d cond %.1e' % (name, n, r['dense_largest_system'], r['condition_est_max'])]
        base = {}
        for p in ('VV', 'HH'):
            G = r[p][0].reshape(12, 12); base[p] = G; line.append('%s recip %.1e' % (p, np.max(abs(G-G.T))/np.max(abs(G))))
        rv = run(P49, geo(n, cardrev=True, **kw), 1., A, obs=A)
        line.append('reversal VV %.1e HH %.1e' % tuple(rel(rv[p][0].reshape(12, 12), base[p]) for p in ('VV', 'HH')))
        al = np.deg2rad(30.); Rm = np.array([[np.cos(al), -np.sin(al)], [np.sin(al), np.cos(al)]])
        rr = run(P49, geo(n, T=lambda p: Rm@p, **kw), 1., A, obs=A)
        line.append('rot30 VV %.1e HH %.1e' % tuple(min(rel(np.roll(np.roll(rr[p][0].reshape(12, 12), q, 0), q, 1), base[p]) for q in (1, -1)) for p in ('VV', 'HH')))
        d = np.array([.37, -.21]); k = 2*np.pi*1e9/C0
        rt = run(P49, geo(n, T=lambda p: p + d, **kw), 1., A, obs=A)
        ph = np.exp(1j*k*(np.cos(np.deg2rad(A))*d[0] + np.sin(np.deg2rad(A))*d[1]))
        line.append('shift VV %.1e HH %.1e' % tuple(min(rel(rt[p][0].reshape(12, 12)*np.outer(ph, ph)**s, base[p]) for s in (1, -1)) for p in ('VV', 'HH')))
        rs = run(P49, geo(n, scale=1/.0254, **kw), 1., A, obs=A, units='inches') if n == 8 else None
        if rs is not None and not rs.get('error'): line.append('inch-units VV %.1e HH %.1e' % tuple(rel(rs[p][0].reshape(12, 12), base[p]) for p in ('VV', 'HH')))
        elif rs is not None: line.append('inch-units: ' + rs['error'][:80])
        rs = run(P49, geo(n, scale=2.5, **kw), 1/2.5, A, obs=A) if n == 8 else None
        if rs is not None: line.append('x2.5 size, f/2.5: VV %.1e HH %.1e' % tuple(rel(rs[p][0].reshape(12, 12), base[p]) for p in ('VV', 'HH')))
        print(*line, sep='\n     ', flush=True)
print('== power balance: (ext - scat)/ext; lossless bodies')
O = np.arange(0., 360., 2.)
for name, zs, m1, m2 in (('lossless diel, reactive -200j', -200j, (3.4+0j, 1+0j), (2.2+0j, 1.1+0j)), ('lossless diel, reactive +150j', 150j, (3.4+0j, 1+0j), (2.2+0j, 1.1+0j)),
                         ('lossless diel, R=120', 120+0j, (3.4+0j, 1+0j), (2.2+0j, 1.1+0j)), ('lossy diel, reactive', -200j, (3.4-.08j, 1+0j), (2.2-.18j, 1.1-.015j)),
                         ('lossless diel, NEGATIVE R=-120', -120+0j, (3.4+0j, 1+0j), (2.2+0j, 1.1+0j))):
    for cname, card in (('straight', ((-.045, 0.), (.055, 0.))), ('oblique', ((-.045, 0.), (-.02, .05), (.02, .06), (.055, 0.)))):
        for n in (8, 32):
            inc = [21., 111., 251.]
            r = run(P49, geo(n, card=card, zs=zs, m1=m1, m2=m2), 1., inc, obs=np.r_[O, [i + 180. for i in inc]])
            if r.get('error'): print(name, cname, n, r['error'][:200]); continue
            k = 2*np.pi*1e9/C0; line = ['%-32s %-8s n=%-2d' % (name, cname, n)]
            for p in ('VV', 'HH'):
                G = r[p][0].reshape(3, -1); scat = np.sum(abs(G[:, :len(O)])**2, axis=1)*np.deg2rad(2.)/(8*np.pi*k)
                ext = np.array([G[i, len(O)+i].imag for i in range(3)])/k
                line.append(p + ' ' + ' '.join('%+.2e' % v for v in (ext - scat)/abs(ext)))
            print(*line, flush=True)
