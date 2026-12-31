from b1 import *

res = {}
a = np.arctan((1 + np.sqrt(5)) / 2)
rot = np.array([[np.cos(a), -np.sin(a), 0], [np.sin(a), np.cos(a), 0], [0, 0, 1]])
g = Mesh(sphere(0.44, 3) @ rot).operators().incident(az)
for detune in [1.0e-4, 1.0e-6, 1.0e-7, 1.0e-8]:
    z = 1 + detune
    A, B = g.system(z)
    lu = la.lu_factor(A.astype("F"))
    x = la.lu_solve(lu, B.astype("F")).astype(complex)
    y = db(g.field(x, z) * wave**2)
    r = db(g.field(solve(A, B), z) * wave**2)
    dx = la.lu_solve(lu, (B - A @ x).astype("F"))
    u = abs(db(g.field(x + dx, z) * wave**2) - r)
    print(detune, cond(A), y[0], r[0], u.max(), sum(u > 3))
    res["matched", freq, str(detune)] = y, r, u
save("null", res)
plot("null", res, [("matched", freq, 0, ["1e-06"]), ("matched", freq, 1, ["1e-07"])])
