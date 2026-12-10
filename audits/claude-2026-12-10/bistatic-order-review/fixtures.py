"""Write the review fixtures (.geo, metres)."""
import numpy as np, sys
INC = [200, 15, 90, 310.5, 45, 123, 271]
OBS = [310.5, 0, 180, 15, 97.25, 271, 45, 222, 135, 359, 60, 200, 123, 90, 30.5, 250, 5]
C = (0.013, -0.021); M = 360
def eq_area_radius(r, m=M):  # polygon with the area of the circle
    return r * np.sqrt(2 * np.pi / (m * np.sin(2 * np.pi / m)))
def circle(r, m=M):
    t = -2 * np.pi * np.arange(m + 1) / m   # clockwise, as GHOST requires
    p = np.c_[C[0] + r * np.cos(t), C[1] + r * np.sin(t)]; p[-1] = p[0]
    return p
def poly(points):
    p = np.array(list(points) + [points[0]], float)[::-1]; return p   # listed CCW, written CW
def seg(name, typ, props, p, n=0):
    rows = "\n".join(f"{a[0]:.12g} {a[1]:.12g} {b[0]:.12g} {b[1]:.12g}" for a, b in zip(p[:-1], p[1:]))
    return f"Segment: {name} {typ}\nproperties: {typ} {n} {props}\n{rows}\n\n"
def geo(title, segs, diel):
    return f"Title: {title}\n\n" + "".join(segs) + "IBCS_Resistances:\n\nDielectrics:\n" + diel + "\n"
FIN_IN = [(-0.060, -0.012), (0.050, -0.020), (0.070, 0.004), (-0.020, 0.028)]
FIN_OUT = [(-0.070, -0.020), (0.055, -0.030), (0.082, 0.004), (-0.022, 0.040)]
if __name__ == "__main__":
    d = sys.argv[1]
    open(d + "/f1_coated.geo", "w").write(geo("F1 off-centre coated PEC cylinder",
        [seg("outer", 3, "0 1 0", circle(eq_area_radius(0.040))), seg("inner", 4, "0 1 0", circle(eq_area_radius(0.030)))], "1 3.0 -0.2 1.0 0.0"))
    open(d + "/f1b_diel.geo", "w").write(geo("F1b off-centre dielectric cylinder",
        [seg("outer", 3, "0 1 0", circle(eq_area_radius(0.040)))], "1 2.5 -0.1 1.0 0.0"))
    open(d + "/f2_fin.geo", "w").write(geo("F2 asymmetric coated fin",
        [seg("outer", 3, "0 1 0", poly(FIN_OUT), -20), seg("inner", 4, "0 1 0", poly(FIN_IN), -20)], "1 2.6 -0.13 1.0 0.0"))
