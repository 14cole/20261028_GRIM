"""Weak Maue form = direct normal Hessian form for complete P1 hats: multiprecision check with exact geometry.
Normals, tangents and lengths are formed in multiprecision from the (double) endpoints, so the identity should hold
to the quadrature accuracy. Also: the same comparison for an INCOMPLETE hat (one panel of a hat removed) to show
that the endpoint terms do not cancel there, i.e. that the completeness requirement is necessary.
usage: fx_identity.py OUT.json"""
import json, sys, numpy as np, mpmath as mp
mp.mp.dps = 50
def gauss(m):
    xs, _ = np.polynomial.legendre.leggauss(m); nodes = []
    for x0 in xs:
        x = mp.mpf(float(x0))
        for _ in range(8):
            p0, p1 = mp.mpf(1), x
            for l in range(2, m+1): p0, p1 = p1, ((2*l-1)*x*p1 - (l-1)*p0)/l
            dp = m*(x*p1 - p0)/(x*x - 1); x -= p1/dp
        p0, p1 = mp.mpf(1), x
        for l in range(2, m+1): p0, p1 = p1, ((2*l-1)*x*p1 - (l-1)*p0)/l
        dp = m*(x*p1 - p0)/(x*x - 1); nodes.append(((x+1)/2, 1/((1 - x*x)*dp*dp)))
    return nodes
def pair(i_panels, j_panels, K, GQ, flip_j=1):
    """i_panels: list of (p0, p1, local index of the hat node). Returns (direct, weak, endpoint term)."""
    direct = mp.mpc(0); weak = mp.mpc(0)
    G = lambda r: mp.mpc(0, .25)*mp.hankel2(0, K*r); dG = lambda r: -mp.mpc(0, .25)*K*mp.hankel2(1, K*r)
    for p0, p1, a in i_panels:
        so = [p1[0]-p0[0], p1[1]-p0[1]]; lo = mp.sqrt(so[0]**2 + so[1]**2); no = [-so[1]/lo, so[0]/lo]
        for q0, q1, b in j_panels:
            ss = [q1[0]-q0[0], q1[1]-q0[1]]; ls = mp.sqrt(ss[0]**2 + ss[1]**2); ns = [-flip_j*ss[1]/ls, flip_j*ss[0]/ls]
            nn = no[0]*ns[0] + no[1]*ns[1]; da = 1 if a else -1; db = 1 if b else -1
            ad = ag = agp = mp.mpc(0)
            for t, wt in GQ:
                x0, x1 = p0[0] + t*so[0], p0[1] + t*so[1]; fa = t if a else 1 - t
                for u, wu in GQ:
                    dx, dy = x0 - (q0[0] + u*ss[0]), x1 - (q0[1] + u*ss[1]); r = mp.sqrt(dx*dx + dy*dy); fb = u if b else 1 - u
                    g = G(r); gp = dG(r); A = (dx*no[0] + dy*no[1])/r; B = (dx*ns[0] + dy*ns[1])/r
                    ad += wt*wu*fa*fb*(-K*K*g*A*B + gp/r*(nn - 2*A*B)); ag += wt*wu*g; agp += wt*wu*fa*fb*g
            direct += lo*ls*ad; weak += da*db*ag - K*K*nn*lo*ls*agp
    return direct, weak
P = lambda x, y: [mp.mpf(x), mp.mpf(y)]
# two complete hats on different, arbitrarily oriented polylines (unequal panel lengths, a corner at each node)
hat_i = [(P('0.013', '-0.004'), P('0.021', '0.007'), 1), (P('0.021', '0.007'), P('0.034', '0.0055'), 0)]
hat_j = [(P('0.401', '0.103'), P('0.4135', '0.0921'), 1), (P('0.4135', '0.0921'), P('0.4172', '0.1081'), 0)]
rep = dict(rows=[])
for kname, K in (('2', mp.mpc(2)), ('0.05', mp.mpc('0.05')), ('30', mp.mpc(30)), ('2-0.3j', mp.mpc(2, '-0.3')), ('3-3j', mp.mpc(3, -3)), ('40-1j', mp.mpc(40, -1))):
    for order in (12, 20, 28):
        GQ = gauss(order)
        d, w = pair(hat_i, hat_j, K, GQ); row = dict(k=kname, order=order, complete=float(abs(d - w)/abs(d)))
        d2, w2 = pair(hat_i[:1], hat_j, K, GQ); row['one_panel_of_observation_hat_missing'] = float(abs(d2 - w2)/abs(d2))
        d3, w3 = pair(hat_i, hat_j[1:], K, GQ); row['one_panel_of_source_hat_missing'] = float(abs(d3 - w3)/abs(d3))
        d4, w4 = pair(hat_i, hat_j, K, GQ, flip_j=-1); row['source_normal_flipped_relative_to_tangent'] = float(abs(d4 - w4)/abs(d4))
        rep['rows'].append(row); print(row)
open(sys.argv[1], 'w').write(json.dumps(rep))
