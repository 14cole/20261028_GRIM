"""Rocket bodies put together from solids, the nose with a coating of its own: is the coating on the right part of the found round body?

usage: po_assembled_coated.py x [GHZ]     Right: GHOST's solution of the whole outline with the coating on its nose (sheet impedance 100 ohm).
"""
from po_assembled_outline import *
ghz = float(sys.argv[2]) if len(sys.argv) > 2 else 1.5; az = np.arange(0, 181, 3.); looks = np.stack([np.sin(np.radians(az)), 0*az, np.cos(np.radians(az))], 1); Z = np.array([[0], [100/376.730313668]], complex)
solve = lambda body: rb.solved_fields(body, looks, [ghz], impedance=Z)[:, 0]
right = solve(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), np.asarray(line, float), (np.asarray(line)[1:, 1] >= H-1e-9).astype(int), 1., 0., 36))
bare = solve(rb.RoundBody(np.array([0., 0, 1]), np.zeros(3), np.asarray(line, float), np.zeros(len(line)-1, int), 1., 0., 36))
print(f'the coating changes the body by up to {np.abs(db(right)-db(bare)).max():.1f} dB')
for name, parts in cases.items():
    if 'open' in name or 'payload' in name: continue
    skin = np.concatenate([np.full(len(p), int(i == 0)) for i, p in enumerate(parts)]); T = np.concatenate(parts)
    if len(parts) == 1 or name.startswith('one solid'): skin = np.concatenate([(p[:, :, 1+1].min(axis=1) >= H-1e-6).astype(int) if i == 0 else np.zeros(len(p), int) for i, p in enumerate(parts)])
    body = rb.find_round_body(T, skin)
    if body is None: print(f'{name:62s} no round body found'); continue
    at = body.outline; coated = np.concatenate([np.sort(at[[i, i+1], 1]) for i in np.flatnonzero(body.skin == 1)]) if (body.skin == 1).any() else np.zeros(1); got = solve(body); off = np.abs(db(got)-db(right))
    print(f'{name:62s} coated from {coated.min():.3f} to {coated.max():.3f} m, off by {np.sqrt(np.mean(off**2)):.2f} dB rms, {off.max():.1f} at most, {100*np.mean(off < 3):.0f}% within 3 dB')
