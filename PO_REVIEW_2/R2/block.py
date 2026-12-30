"""Identity control on a fixed discretization. No alteration of the physical boundary."""
from pathlib import Path
import csv
import os
import resource
import subprocess
import sys
import tempfile
import time

for key in ("OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS", "OMP_NUM_THREADS"):
    os.environ[key] = "1"
import numpy as np
from scipy.linalg import lu_solve, lu_factor, get_lapack_funcs

OUT = Path(__file__).resolve().parent
F4 = "74a63159f82d4c92bb5e8c67fb76d7826c12a29f"
SRC = "PO_SOLVER_CROSS_REVIEW/followup/maxwell/"
AZ = np.arange(0, 181, 5)


def load_f4(work):
    for name in ("independent.py", "family.py", "models.py", "kernel.cpp", "part.cpp"):
        native = subprocess.check_output(["git", "show", F4 + ":" + SRC + name], cwd=OUT)
        (work / name).write_bytes(native)
        if name.endswith(".cpp"):
            subprocess.run(["g++", "-O3", "-std=c++17", "-shared", "-fPIC",
                            name, "-o", name[:-4]+".so"], cwd=work, check=True)
    sys.path.insert(0, str(work))
    import family
    family.A, family.E = AZ, np.array([0])
    return family


def cylinder(n):
    # 16 sided cylinder. Coordinate order is x, y, z. Tag two central axial bands.
    triangles, sector = [], []
    def p(x, j, r=.02):
        angle = 2 * np.pi * (j % 16 - .5) / 16
        return np.array([x, r * np.cos(angle), r * np.sin(angle)])

    def triangle(a,b,c,tag=-1):
        def node(i,j):
            return a + (b-a)*i/n + (c-a)*j/n
        for i in range(n):
            for j in range(n-i):
                triangles.append([node(i,j), node(i+1,j), node(i,j+1)])
                sector.append(tag)
                if i+j+1 < n:
                    triangles.append([node(i+1,j), node(i+1,j+1), node(i,j+1)])
                    sector.append(tag)

    axial = np.linspace(.06, -.06, 9)
    for j in range(16):
        triangle(p(.06,j,0.),p(.06,j),p(.06,j+1))
        triangle(p(-.06,j,0.),p(-.06,j+1),p(-.06,j))
        for i,(x,y) in enumerate(zip(axial,axial[1:])):
            tag = j if i in (3,4) else -1
            triangle(p(x,j),p(y,j),p(y,j+1),tag)
            triangle(p(x,j),p(y,j+1),p(x,j+1),tag)
    t = np.round(triangles,13)
    assert np.min(np.linalg.det(t)) > 0
    return t, np.array(sector)


def factor(z):
    lu, piv = lu_factor(z)
    reciprocal, info = get_lapack_funcs("gecon", (lu,))(lu, np.linalg.norm(z,1))
    assert info == 0 and reciprocal > 0
    return (lu,piv), 1 / reciprocal


def experiment(f4, n, ghz, diagnostic, levels):
    triangles, sector = cylinder(n)
    t, ed, N = f4.mesh(triangles)
    start = time.perf_counter()
    Z, B = f4.data(t, ed, N, ghz, 0)
    np.testing.assert_allclose(Z, Z.T, atol=1e-13)
    full, cond_full = factor(Z)
    exact = lu_solve(full, B)
    ref = f4.bilinear(B, exact).diagonal(axis1=1,axis2=2)
    base_s = time.perf_counter() - start
    db = f4.level(ref)
    peak = db.max()
    for count in (1,4):
        # The original panels are reinserted. Assign all straddling supports to D.
        tags = (sector >= 0) & (sector < count)
        touches = np.bincount(np.abs(ed[tags].ravel()) - 1, minlength=N)
        keep, local = np.flatnonzero(touches == 0), np.flatnonzero(touches > 0)
        both = int((touches == 1).sum())
        assert both == 2 * (count+2) * n
        A = Z[np.ix_(keep,keep)]
        C = Z[np.ix_(keep,local)]
        D = Z[np.ix_(local,local)]
        V, W = B[keep], B[local]
        for label in ("F4", "restrict_full_inverse", "inverse_identity"):
            start = time.perf_counter()
            RHS = np.hstack((V, C))
            cond_LL = None
            if label != "F4":
                expansion = np.zeros((N,RHS.shape[1]),complex)
                expansion[keep] = RHS
                applied = lu_solve(full, expansion)
                action = applied[keep]
                if label == "inverse_identity":
                    # Test the block inverse identity by extracting just the columns at L.
                    columns = np.zeros((N,len(local)),complex)
                    columns[local, np.arange(len(local))] = 1
                    inverse_columns = lu_solve(full, columns)
                    ll, cond_LL = factor(inverse_columns[local])
                    action -= inverse_columns[keep] @ lu_solve(ll, applied[local])
                    del columns, inverse_columns
                del applied, expansion
                cond_A = None
            else:
                fac, cond_A = factor(A)
                action = lu_solve(fac, RHS)
            defect = np.linalg.norm(A @ action - RHS) / np.linalg.norm(RHS)
            Y, T = np.hsplit(action,[B.shape[1]])
            schur, cond_S = factor(D - C.T @ T)
            J = np.empty_like(B)
            J[local] = lu_solve(schur, W - C.T @ Y)
            J[keep] = Y - T @ J[local]
            field = f4.bilinear(B,J).diagonal(axis1=1,axis2=2)
            duration = time.perf_counter() - start
            err = f4.level(field) - db
            if label != 'restrict_full_inverse':
                assert np.max(abs(err)) < 1e-7
            diagnostic.writerow([n,ghz,count,len(t),N,len(keep),len(local),both,label,
                                 cond_full,cond_A,cond_S,cond_LL,defect,
                                 np.linalg.norm(Z@J-B)/np.linalg.norm(B),
                                 abs(err).max(),base_s,duration,
                                 resource.getrusage(resource.RUSAGE_SELF).ru_maxrss / 1024])
            for i, az in enumerate(AZ):
                for j, pol in enumerate(("VV","HH")):
                    levels.writerow([n,ghz,count,label,az,0,pol,db[i,j],f4.level(field[i,j]),
                                     err[i,j],peak-db[i,j],abs(field[i,j]-ref[i,j])])


def support_counts(f4):
    """Count exact two-triangle identities and single-triangle seam supports."""
    with (OUT / "supports.csv").open("w") as handle:
        writer = csv.writer(handle, lineterminator="\n")
        writer.writerow("n kind bare_triangles triangles bare_N N shared_supports "
                        "old_only new_only seam_edges removed_panels added_panels".split())
        for n in (1,2,3,4):
            bare, _, orig = f4.prepare("plain",n)
            base_triangles = {t.tobytes() for t in bare}
            for kind in ("four","wing","straight"):
                t, _, changed = f4.prepare(kind,n)
                same = set(orig) & set(changed)
                seam = sum(sum(half[2] in base_triangles for half in support)==1
                           for support in changed)
                common = len(base_triangles & {tri.tobytes() for tri in t})
                writer.writerow([n,kind,len(bare),len(t),len(orig),len(changed),
                                 len(same),len(orig)-len(same),len(changed)-len(same),
                                 seam,len(bare)-common,len(t)-common])


def main():
    with tempfile.TemporaryDirectory() as work, (OUT/"blocks.csv").open("w") as a, \
            (OUT/"block_levels.csv").open("w") as b:
        diagnostic, levels = csv.writer(a, lineterminator="\n"),csv.writer(b, lineterminator="\n")
        diagnostic.writerow("n GHz sector_count triangles N unchanged changed crossing test "
                            "cond_Z cond_A cond_S cond_LL A_relative_defect full_relative_defect max_abs_dB "
                            "assembly_full_s test_increment_s process_high_water_MiB".split())
        levels.writerow("n GHz sector_count test az_deg el_deg pol direct_dBsm test_dBsm "
                        "error_dB depth_dB abs_complex_error_m".split())
        f4 = load_f4(Path(work))
        support_counts(f4)
        for n in (1,2):
            for ghz in (1,3):
                experiment(f4,n,ghz,diagnostic,levels)


if __name__ == "__main__":
    main()
