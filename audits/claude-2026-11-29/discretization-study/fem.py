"""Finite elements with a perfectly matched layer for a coated conductor (written for this study).

Unknown: the scattered field u_s on a triangulation of the coating, an air buffer and a Cartesian PML.
P2 triangles. exp(+j w t); incident plane wave exp(+j k x.d) arriving from the look direction d.

  TM (E_z):  a = 1/mu,  b = eps,  u_s = -u_i on the conductor
  TE (H_z):  a = 1/eps, b = mu,   a dn(u_s + u_i) = 0 on the conductor (natural)

Weak form, v vanishing on Dirichlet boundaries:
  int A grad u_s . grad v - k0^2 B u_s v  =  - int_coating (a-1) grad u_i . grad v - k0^2 (b-1) u_i v   - [TE] int_conductor dn(u_i) v
(the right-hand side vanishes for a transparent shell under TM and reduces to the bare conductor's Neumann data under TE).

Far field: F(d) = int grad(psi) . (u_s grad w - w grad u_s) dA with w = exp(+j k x.d) and psi a cutoff that is 1 near
the body and 0 before the PML.  This equals the contour form  oint w (dn u_s - j k n.d u_s)  used by the boundary solvers,
but needs no derivative of the finite-element solution on a curve.
"""
import time
import numpy as np
import scipy.sparse as sp
import scipy.sparse.linalg as spla
import triangle
from skfem import MeshTri, Basis, ElementTriP2, ElementTriP1, ElementTriP0, BilinearForm, FacetBasis
from skfem.helpers import dot, grad

C0 = 299792458.0


def _poly_segments(v, start):
    n = len(v)
    return [(start + i, start + (i + 1) % n) for i in range(n)]


def _inside(points, poly):
    x, y = points[:, 0], points[:, 1]; inside = np.zeros(len(points), bool)
    for a, b in zip(poly, np.roll(poly, -1, axis=0)):
        if a[1] != b[1]:
            cross = ((a[1] > y) != (b[1] > y)) & (x < a[0] + (y - a[1]) * (b[0] - a[0]) / (b[1] - a[1]))
            inside ^= cross
    return inside


def _interior_point(poly):
    """A point strictly inside a simple polygon."""
    c = poly.mean(axis=0)
    if _inside(c[None], poly)[0]:
        return c
    for i in range(len(poly)):
        a, b, d = poly[i - 1], poly[i], poly[(i + 1) % len(poly)]
        p = (a + b + d) / 3
        if _inside(p[None], poly)[0]:
            return p
    raise ValueError("no interior point found")


def build_mesh(outer, core, k0, index, ppw=10.0, air=0.35, pml=0.6, corner_ratio=0.0, corner_min=None):
    """Triangulate coating + air buffer + PML.  air and pml are in free-space wavelengths.

    index = |sqrt(eps mu)| of the coating.  corner_ratio > 0 grades the mesh toward every polygon corner:
    target size near a corner is max(corner_min, corner_ratio * distance).
    """
    lam = 2 * np.pi / k0
    lo, hi = outer.min(axis=0), outer.max(axis=0)
    b0, b1 = lo - air * lam, hi + air * lam                # air box
    p0, p1 = b0 - pml * lam, b1 + pml * lam                # outer boundary
    box = lambda a, b: np.array([(a[0], a[1]), (b[0], a[1]), (b[0], b[1]), (a[0], b[1])])
    loops = [box(p0, p1), box(b0, b1), np.asarray(outer, float)] + ([] if core is None else [np.asarray(core, float)])
    h_air, h_coat = lam / ppw, lam / index / ppw
    vertices, segments, start = [], [], 0
    for i, loop in enumerate(loops):
        h = h_air if i < 2 else h_coat
        dense = []
        for a, b in zip(loop, np.roll(loop, -1, axis=0)):
            n = max(1, int(np.ceil(np.linalg.norm(b - a) / h)))
            dense.extend(a + (b - a) * (j / n) for j in range(n))
        dense = np.array(dense)
        vertices.append(dense); segments += _poly_segments(dense, start); start += len(dense)
    data = dict(vertices=np.vstack(vertices), segments=np.array(segments))
    conductor = loops[-1] if core is not None else loops[2]
    data["holes"] = np.array([_interior_point(conductor)])
    regions = [[*(p0 + 0.25 * pml * lam), 3, 0.5 * h_air**2], [*(b0 + 0.3 * air * lam * np.array([1, 1])), 2, 0.5 * h_air**2]]
    if core is not None:
        # a point in the coating: just inside an outer vertex, toward the nearest core vertex
        for v in outer:
            w = core[np.argmin(np.linalg.norm(core - v, axis=1))]
            p = v + 0.5 * (w - v)
            if _inside(p[None], outer)[0] and not _inside(p[None], core)[0]:
                regions.append([*p, 1, 0.5 * h_coat**2]); break
        else:
            raise ValueError("no coating seed point")
    data["regions"] = np.array(regions)
    tri = triangle.triangulate(data, "pq30aA")
    corners = np.vstack([np.asarray(outer, float)] + ([] if core is None else [np.asarray(core, float)]))
    if corner_ratio > 0:
        hmin = corner_min if corner_min is not None else h_coat / 64
        for _ in range(12):
            p, t = tri["vertices"], tri["triangles"]
            centroid = p[t].mean(axis=1)
            dist = np.min(np.linalg.norm(centroid[:, None, :] - corners[None, :, :], axis=2), axis=1)
            attr = tri["triangle_attributes"][:, 0]
            base = np.where(attr == 1, h_coat, h_air)
            target = np.minimum(base, np.maximum(hmin, corner_ratio * dist))
            area = 0.5 * np.abs(np.cross(p[t[:, 1]] - p[t[:, 0]], p[t[:, 2]] - p[t[:, 0]]))
            want = 0.5 * target**2
            if np.all(area <= 1.5 * want):
                break
            tri["triangle_max_area"] = np.where(area > 1.5 * want, want, -1.0)
            tri = triangle.triangulate(tri, "rpq30aA")
    geometry = dict(lam=lam, air_box=(b0, b1), outer_box=(p0, p1), pml=pml * lam, air=air * lam, body=(lo, hi))
    return tri["vertices"], tri["triangles"], tri["triangle_attributes"][:, 0].astype(int), geometry


def solve(outer, core, ghz, eps, mu, angles_deg, ppw=10.0, air=0.35, pml=0.6, pml_decay=1e-7,
          corner_ratio=0.0, corner_min=None):
    t0 = time.perf_counter()
    k0 = 2 * np.pi * ghz * 1e9 / C0
    eps, mu = complex(eps), complex(mu)
    transparent = core is not None and eps == 1 and mu == 1
    p, t, attr, geo = build_mesh(np.asarray(outer, float), None if core is None else np.asarray(core, float), k0,
                                 abs(np.sqrt(eps * mu)), ppw, air, pml, corner_ratio, corner_min)
    mesh = MeshTri(p.T.copy(), t.T.copy())
    basis = Basis(mesh, ElementTriP2(), intorder=5)
    basis0 = basis.with_element(ElementTriP0())
    b0, b1 = geo["air_box"]; d = geo["pml"]
    sigma0 = 1.5 * np.log(1 / pml_decay) / d                 # int_0^d sigma = ln(1/decay)/2  -> round trip = decay

    def stretch(x, lo_, hi_):
        depth = np.maximum(0, np.maximum(lo_ - x, x - hi_)) / d
        return 1 - 1j * sigma0 * depth**2 / k0

    coating = (attr == 1).astype(float)
    t_mesh = time.perf_counter() - t0
    fields, info = {}, dict(dofs=int(basis.N), triangles=int(t.shape[0]), mesh_s=t_mesh, k0=k0)
    angles = np.asarray(angles_deg, float)
    dirs = np.column_stack((np.cos(np.deg2rad(angles)), np.sin(np.deg2rad(angles))))
    X = basis.doflocs.T                                      # (ndof, 2)
    Ui = np.exp(1j * k0 * X @ dirs.T)                        # nodal incident field, one column per angle

    # boundaries: outer box (Dirichlet 0) and the conductor
    boundary = mesh.boundary_facets()
    mid = mesh.p[:, mesh.facets[:, boundary]].mean(axis=1).T
    p0, p1 = geo["outer_box"]; tol = 1e-9 * np.linalg.norm(p1 - p0)
    on_outer = (np.abs(mid[:, 0] - p0[0]) < tol) | (np.abs(mid[:, 0] - p1[0]) < tol) | (np.abs(mid[:, 1] - p0[1]) < tol) | (np.abs(mid[:, 1] - p1[1]) < tol)
    outer_dofs = basis.get_dofs(boundary[on_outer]).all()
    pec_facets = boundary[~on_outer]
    pec_dofs = basis.get_dofs(pec_facets).all()

    # far-field functional on a band of air between the body and the PML
    lo, hi = geo["body"]
    r1, r2 = 0.25 * geo["air"], 0.85 * geo["air"]
    def cutoff_gradient(x, y):
        dx = np.maximum(0, np.maximum(lo[0] - x, x - hi[0])); dy = np.maximum(0, np.maximum(lo[1] - y, y - hi[1]))
        rho = np.maximum(dx, dy)                             # Chebyshev distance from the bounding box
        s = np.clip((rho - r1) / (r2 - r1), 0, 1)
        dpsi = -6 * s * (1 - s) / (r2 - r1)                  # psi = 1 - (3 s^2 - 2 s^3)
        gx = np.where(dx >= dy, np.sign(x - 0.5 * (lo[0] + hi[0])), 0.0) * dpsi
        gy = np.where(dx < dy, np.sign(y - 0.5 * (lo[1] + hi[1])), 0.0) * dpsi
        return gx, gy
    cent = mesh.p[:, mesh.t].mean(axis=1)
    cdx = np.maximum(0, np.maximum(lo[0] - cent[0], cent[0] - hi[0])); cdy = np.maximum(0, np.maximum(lo[1] - cent[1], cent[1] - hi[1]))
    crho = np.maximum(cdx, cdy)
    hmax = np.sqrt(2 * np.max(0.5 * np.abs(np.cross((mesh.p[:, mesh.t[1]] - mesh.p[:, mesh.t[0]]).T, (mesh.p[:, mesh.t[2]] - mesh.p[:, mesh.t[0]]).T))))
    band = np.nonzero((crho > r1 - 2 * hmax) & (crho < r2 + 2 * hmax) & (attr == 2))[0]
    bb = Basis(mesh, ElementTriP2(), intorder=6, elements=band)
    xq, yq = bb.global_coordinates().value
    wq = bb.dx
    gx, gy = cutoff_gradient(xq, yq)

    for pol in ("TM", "TE"):
        t1 = time.perf_counter()
        a_c, b_c = (1 / mu, eps) if pol == "TM" else (1 / eps, mu)
        a_el = 1 + (a_c - 1) * coating; b_el = 1 + (b_c - 1) * coating
        a_f = basis0.interpolate(a_el.astype(complex)); b_f = basis0.interpolate(b_el.astype(complex))

        @BilinearForm(dtype=np.complex128)
        def system(u, v, w):
            sx, sy = stretch(w.x[0], b0[0], b1[0]), stretch(w.x[1], b0[1], b1[1])
            return w["a"] * (sy / sx * u.grad[0] * v.grad[0] + sx / sy * u.grad[1] * v.grad[1]) - k0**2 * w["b"] * sx * sy * u * v

        A = system.assemble(basis, a=a_f, b=b_f).tocsr()
        if transparent or core is None:
            R = sp.csr_matrix(A.shape, dtype=complex)
        else:
            da = basis0.interpolate(((a_c - 1) * coating).astype(complex)); db = basis0.interpolate(((b_c - 1) * coating).astype(complex))

            @BilinearForm(dtype=np.complex128)
            def source(u, v, w):
                return w["a"] * dot(grad(u), grad(v)) - k0**2 * w["b"] * u * v
            R = source.assemble(basis, a=da, b=db).tocsr()
        rhs = -(R @ Ui)
        dirichlet = outer_dofs
        values = np.zeros((basis.N, len(angles)), complex)
        if pol == "TM":
            dirichlet = np.union1d(outer_dofs, pec_dofs)
            values[pec_dofs] = -Ui[pec_dofs]
        else:
            fb = FacetBasis(mesh, ElementTriP2(), facets=pec_facets, intorder=6)

            @BilinearForm(dtype=np.complex128)
            def nx(u, v, w): return w.n[0] * u * v
            @BilinearForm(dtype=np.complex128)
            def ny(u, v, w): return w.n[1] * u * v
            Bx, By = nx.assemble(fb).tocsr(), ny.assemble(fb).tocsr()
            # dn u_i with n pointing into the conductor = the mesh's outward normal there
            rhs = rhs - (Bx @ (1j * k0 * dirs[:, 0][None, :] * Ui) + By @ (1j * k0 * dirs[:, 1][None, :] * Ui))
        free = np.setdiff1d(np.arange(basis.N), dirichlet)
        rhs_free = rhs[free] - A[free][:, dirichlet] @ values[dirichlet]
        t2 = time.perf_counter()
        lu = spla.splu(A[free][:, free].tocsc())
        t3 = time.perf_counter()
        U = values
        U[free] = lu.solve(np.ascontiguousarray(rhs_free))
        t4 = time.perf_counter()
        # far field: F = int grad(psi) . (u grad w - w grad u)
        Uq = np.zeros((len(band), xq.shape[1], len(angles)), complex)
        Gxq = np.zeros_like(Uq); Gyq = np.zeros_like(Uq)
        dofs = bb.element_dofs                                # (nloc, nband)
        for i in range(dofs.shape[0]):
            phi = bb.basis[i][0]
            Uloc = U[dofs[i]]                                 # (nband, nangles)
            Uq += phi.value[:, :, None] * Uloc[:, None, :]
            Gxq += phi.grad[0][:, :, None] * Uloc[:, None, :]; Gyq += phi.grad[1][:, :, None] * Uloc[:, None, :]
        W = np.exp(1j * k0 * (xq[:, :, None] * dirs[:, 0] + yq[:, :, None] * dirs[:, 1]))
        gd = gx[:, :, None] * dirs[:, 0] + gy[:, :, None] * dirs[:, 1]
        integrand = Uq * (1j * k0 * gd) * W - W * (gx[:, :, None] * Gxq + gy[:, :, None] * Gyq)
        fields[pol] = np.einsum("eq,eqa->a", wq, integrand)
        info[pol] = dict(assemble_s=t2 - t1, factor_s=t3 - t2, solve_s=t4 - t3, project_s=time.perf_counter() - t4,
                         free_dofs=int(len(free)), factor_nnz=int(lu.L.nnz + lu.U.nnz))
    info["wall_s"] = time.perf_counter() - t0
    fields["info"] = info
    return fields
