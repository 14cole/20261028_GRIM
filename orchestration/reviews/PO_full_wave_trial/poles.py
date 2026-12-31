"""MESH.npy GHZ [K=16] [D=.001] [SPAN=5]: the false resonances of a closed metal body within SPAN MHz of GHZ, in the electric field equation.
First all from one linearization at GHZ, then each again at its own frequency: half width, its part R / (f - f_p) of every look, and the looks without it."""
import sys; from inner import *
def refined(B, fp, x, Z1, L, E):
    """One false resonance from the matrix at its own frequency: complex frequency, residue of every look, looks as solved there, looks without it."""
    for turn in range(4):
        lu = lu_factor(B.Z(fp), overwrite_a=True, check_finite=False)
        for _ in range(3): y = -lu_solve(lu, Z1 @ x, check_finite=False); m = (x.conj() @ y) / (x.conj() @ x); x = y / np.linalg.norm(y)
        off = 1 / m
        if abs(off.real) < .1 * abs(off.imag) + 1e-7: break
        fp += off.real
    V = B.rhs(fp, L, E); F = -(V * lu_solve(lu, V, check_finite=False)).sum(0) / (4 * np.pi); R = -(V.T @ x) ** 2 / (x @ (Z1 @ x)) / (4 * np.pi); return fp + off, x, R, F, F - R / (fp - (fp + off))
if __name__ == '__main__':
    f0 = float(sys.argv[2]); opt = dict(a.split('=') for a in sys.argv[3:]); K, D, span = int(opt.get('K', 16)), float(opt.get('D', .001)), float(opt.get('SPAN', 5)) / 1e3; b = time.time(); B = Body(np.load(sys.argv[1])); Z1 = B.Z(f0 + D); Z1 -= B.Z(f0 - D); Z1 /= 2 * D; lu = lu_factor(B.Z(f0), overwrite_a=True, check_finite=False)
    w, U = eigs(LinearOperator((B.N, B.N), matvec=lambda x: -lu_solve(lu, Z1 @ x, check_finite=False), dtype=complex), k=K, which='LM', tol=1e-6, ncv=max(40, 3 * K)); at = 1 / w; o = np.argsort(np.abs(at)); at, U = at[o], U[:, o]; del lu; d, v, h = looks_of(az, el); L = np.concatenate([d, d]) @ TURN.T; E = np.concatenate([v, h]) @ TURN.T
    print(sys.argv[1], B.N, 'unknowns at', f0, f'GHz; reaches {1e3 * np.abs(at).max():.1f} MHz to both sides; {time.time() - b:.0f} s', flush=True); out = []
    for a, x in zip(at, U.T):
        if abs(a.real) > span + .0005: continue
        fp, x, R, F, S = refined(B, f0 + a.real, x, Z1, L, E)
        if abs(fp.real - f0) > span or any(abs(fp - q[0]) < 1e-9 for q in out): continue
        e = np.abs(dB(F) - dB(S)); out.append((fp, R, F, S)); print(f'  {fp.real * 1e3:9.4f} MHz, half width {abs(fp.imag) * 1e3:7.4f} MHz: {100 * (e > 3).mean():5.1f}% of the looks more than 3 dB off at its center, most {e.max():.1f} dB; {time.time() - b:.0f} s', flush=True)
    np.savez(sys.argv[1].replace('gm_', 'poles_').replace('.npy', f'_{f0:g}.npz'), f=np.array([q[0] for q in out]), R=np.array([q[1] for q in out]), F=np.array([q[2] for q in out]), S=np.array([q[3] for q in out]), f0=f0, span=span, N=B.N)
