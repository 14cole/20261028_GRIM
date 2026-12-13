"""Density convergence on the bridge: sheet unknown from GHOST vs the FEM trace.
TM: total E_z on the card (= Zs J).  TE: jump of H_z across the card (= surface current), with the junction exponent.
usage: t_density.py ROOT"""
import sys, numpy as np
root = sys.argv[1]; sys.path.insert(0, root)
from fem import Scene, BRIDGE, ETA0, C0
from scene import ghost_text
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.twod import solver as rcs
from ghost_backend.twod.formulations import sheet_dielectric as sd
ANG = 46.; k0 = 2*np.pi*1e9/C0; Z = 120-35j
cap = {}
orig = rcs._solve_fields
def hook(mesh, matrix, k0_, angles, rhs_builder, diagnostics, label, **kw):
    db = kw['density_builder']; sb = kw['second_density_builder']
    def d2(x): cap['dlp'] = np.array(db(x)); return db(x)
    def s2(x): cap['slp'] = np.array(sb(x)); return sb(x)
    kw['density_builder'] = d2; kw['second_density_builder'] = s2; cap['mesh'] = mesh
    return orig(mesh, matrix, k0_, angles, rhs_builder, diagnostics, label, **kw)
rcs._solve_fields = hook
def ghost(n, pol):
    opts = dict(factorization='dense', basis_order=1, mesh_strategy='global', assembly_threads=1, blas_threads=1)
    with execution_scope(opts, limit_blas=True):
        snap = build_geometry_snapshot(*parse_geometry(ghost_text(n=n, **BRIDGE)))
        fn = rcs.solve_monostatic_rcs_2d_single_polarization
        import inspect
        try: fn(snap, [1.], [ANG], pol=pol, geometry_units='meters')
        except TypeError: fn(snap, [1.], [ANG], polarization=pol, geometry_units='meters')
    mesh = cap['mesh']; ids = sorted({i for e in mesh.elements if e.seg_type == 1 for i in e.node_ids[:2]}); xy = np.array([mesh.nodes[i].xy for i in ids])
    o = np.argsort(xy[:, 0]); ids = np.array(ids)[o]
    return xy[o, 0], cap['slp'][ids, 0], cap['dlp'][ids, 0]
fem = {}
for te in (True, False):
    s = Scene(1e9, te=te, h=.0025, L=24 if te else 12, **BRIDGE); s.amplitudes([ANG]); us = s.us[0]; ui, _ = s.wave(ANG); u = ui + us
    line_lo, line_up = s.low[:, -1], s.up[:, 0]; sel = (s.x >= -.045) & (s.x <= .055)
    fem[te] = (s.x[sel], u[line_lo][sel], u[line_up][sel]); del s
def rel(a, b): return np.max(abs(a-b))/np.max(abs(b))
print('== TM: total E_z on the card (GHOST: Zs*psi/(j k0 eta0) from the single-layer density)')
xf, ulo, uup = fem[False]
for n in (8, 16, 32, 64):
    x, slp, dlp = ghost(n, 'TM'); ref = np.interp(x, xf, ulo.real) + 1j*np.interp(x, xf, ulo.imag)
    cands = {'psi*Zs/(jk eta)': slp*Z/(1j*k0*ETA0), 'conj': np.conj(slp*Z/(1j*k0*ETA0)), '-': -slp*Z/(1j*k0*ETA0), '-conj': -np.conj(slp*Z/(1j*k0*ETA0))}
    best = min(cands, key=lambda c: rel(cands[c], ref)); g = cands[best]
    print('  n=%-3d card nodes %-4d mapping %-16s max|dE|/max|E| %.2e   at the two junction nodes %.2e %.2e' % (n, len(x), best, rel(g, ref), abs(g[0]-ref[0])/abs(ref).max(), abs(g[-1]-ref[-1])/abs(ref).max()))
print('== TE: jump of H_z across the card (GHOST: double-layer density)')
xf, ulo, uup = fem[True]; jump = uup - ulo
d = xf - (-.045); m = (d > 3e-8) & (d < 3e-5); nuL = np.polyfit(np.log(d[m]), np.log(abs(jump[m])), 1)[0]
d2 = .055 - xf; m2 = (d2 > 3e-8) & (d2 < 3e-5); nuR = np.polyfit(np.log(d2[m2]), np.log(abs(jump[m2])), 1)[0]
pred = lambda eps: (2/np.pi)*np.arctan(1/np.sqrt(eps))
print('  FEM jump exponent near left junction %.4f (predicted Re nu %.4f for eps=3.4-0.08j), right %.4f (predicted %.4f for eps=2.2-0.18j)' % (nuL, pred(3.4-.08j).real, nuR, pred(2.2-.18j).real))
for n in (8, 16, 32, 64):
    x, slp, dlp = ghost(n, 'TE'); ref = np.interp(x, xf, jump.real) + 1j*np.interp(x, xf, jump.imag)
    cands = {'+': dlp, '-': -dlp, 'conj': np.conj(dlp), '-conj': -np.conj(dlp)}
    best = min(cands, key=lambda c: rel(cands[c], ref)); g = cands[best]
    print('  n=%-3d card nodes %-4d sign %-6s max|d jump|/max|jump| %.2e  rms %.2e  end values %.1e %.1e  smallest panel %.1e m' % (n, len(x), best, rel(g, ref), np.sqrt(np.mean(abs(g-ref)**2))/abs(ref).max(), abs(g[0]), abs(g[-1]), np.diff(x).min()))
