from b1 import *

res = {}
for m in (6, 7):
    g = Mesh(sphere(0.44, m)).operators(1).incident(az)
    for a in (0, 0.01, 0.1, 1):
        z = (a + 1j * eta / 2) / eta
        A, B = g.system(z)
        print(m, a, cond(A))
        y = db(g.field(solve(A, B), z) * wave**2)
        ref = db(mie(0.44, z) * wave**2)
        res["sphere" + str(m), freq, str(a)] = (
            y,
            ref,
            abs(ref - db(mie(0.44, z, 52) * wave**2)),
        )
save("sensitivity", res)
