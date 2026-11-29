"""Two-dimensional penetrable-body method of fundamental solutions, outgoing H(2)."""
import numpy as np
from scipy import linalg, special


C0 = 299792458.
CENTER = np.array([.013, -.009])
RADIUS = .043
EPS = 3.1 - .35j
MU = 1.25 - .05j
DEGREES = np.arange(0, 360, 2.)
PHI = np.deg2rad(DEGREES)
DIRECTION = np.stack([np.cos(PHI), np.sin(PHI)])


def vertices():
    t = np.arange(12) * (2*np.pi/12)
    radius = RADIUS * (1 + .13*np.cos(2*t+.21) + .1*np.sin(3*t+.73))
    return CENTER + np.column_stack([1.14*radius*np.cos(t), radius*np.sin(t)])


def boundary(shape, count, shift):
    """CCW literal straight edges. Sample in edge-local parameter, excluding vertices."""
    if shape == "circle":
        t = 2*np.pi*(np.arange(count) + shift)/count
        unit = np.column_stack([np.cos(t), np.sin(t)])
        return CENTER + RADIUS*unit, unit
    v = vertices()
    assert count % len(v) == 0
    per_edge = count // len(v)
    edge = np.roll(v, -1, axis=0) - v
    normal = np.column_stack([edge[:, 1], -edge[:, 0]]) / np.linalg.norm(edge, axis=1)[:, None]
    t = (np.arange(per_edge) + shift) / per_edge
    xy = (v[:, None, :] + t[None, :, None]*edge[:, None, :]).reshape(-1, 2)
    return xy, np.repeat(normal, per_edge, axis=0)


def layer(points, normals, sources, wave):
    differences = points[:, None, :] - sources[None, :, :]
    dist = np.linalg.norm(differences, axis=2)
    projection = np.einsum("psd,pd->ps", differences, normals) / dist
    potential = special.hankel2(0, wave*dist)
    derivative = -wave*special.hankel2(1, wave*dist)*projection
    return potential, derivative


def boundary_system(points, normals, exterior_sources, interior_sources, k, alpha):
    efield, eflux = layer(points, normals, exterior_sources, k)
    ifield, iflux = layer(points, normals, interior_sources, k*np.sqrt(EPS*MU))
    incident = np.exp(1j*k*(points@DIRECTION))
    incident_derivative = 1j*(normals@DIRECTION)*incident
    matrix = np.block([[efield, -ifield], [eflux/k, -iflux/(alpha*k)]])
    rhs = np.row_stack([-incident, -incident_derivative])
    return matrix, rhs


def solve(shape, count, delta, freq, pol):
    """Use two source contours and a truncated SVD on the oversampled boundary."""
    k = 2*np.pi*freq*1e9/C0
    alpha = EPS if pol == "TE" else MU
    base, _ = boundary(shape, count, .51)
    exterior_sources = CENTER + (1-delta)*(base-CENTER)
    interior_sources = CENTER + (1+delta)*(base-CENTER)
    points, normals = boundary(shape, 2*count, .5)
    A, b = boundary_system(points, normals, exterior_sources, interior_sources, k, alpha)
    columns = np.linalg.norm(A, axis=0)
    Q, s, Vh = linalg.svd(A / columns, full_matrices=False, check_finite=False)
    rank = int(np.count_nonzero(s/s[0] > 1e-13))
    coeff = (Vh[:rank].conj().T @ ((Q[:, :rank].conj().T @ b)/s[:rank, None])) / columns[:, None]
    # H0(2)(k|x-y|) ~ sqrt(2/pi/k/r) exp(-ikr+i*pi/4) exp(+ik d.y).
    # GHOST's bare B is minus four i times the coefficient of that physical wave.
    obs = np.exp(1j*k*(exterior_sources @ DIRECTION))
    amplitude = -4j*np.sum(coeff[:count]*obs, axis=0)
    valid, vn = boundary(shape, 4*count, .217)
    V, vb = boundary_system(valid, vn, exterior_sources, interior_sources, k, alpha)
    vres = V@coeff-vb
    f, g = np.split(vres, 2, axis=0)
    fit = A@coeff-b
    return amplitude, {
        "sources_per_region": count, "unknowns": 2*count, "collocation_points": len(points),
        "held_out_boundary_points": len(valid), "condition_all_columns": float(s[0]/s[-1]),
        "condition_retained": float(s[0]/s[rank-1]), "rank": rank,
        "training_residual_peak": float(np.max(abs(fit))),
        "heldout_field_jump_peak": float(np.max(abs(f))),
        "heldout_scaled_flux_jump_peak": float(np.max(abs(g))),
        "heldout_field_jump_rms": float(np.sqrt(np.mean(abs(f)**2))),
        "heldout_scaled_flux_jump_rms": float(np.sqrt(np.mean(abs(g)**2))),
        "largest_source_coefficient": float(np.max(abs(coeff))),
    }


def mie(freq, pol, terms=49):
    """Independent modal transmission equations. Center/angle phase is analytic."""
    k = 2*np.pi*freq*1e9/C0
    k1 = k*np.sqrt(EPS*MU)
    alpha = EPS if pol=="TE" else MU
    modes = np.arange(-terms, terms+1)
    coeff = []
    for m in modes:
        lhs = np.array([[special.hankel2(m, k*RADIUS), -special.jv(m, k1*RADIUS)],
                        [special.h2vp(m, k*RADIUS), -k1/(k*alpha)*special.jvp(m, k1*RADIUS)]])
        rhs = -np.array([special.jv(m, k*RADIUS), special.jvp(m, k*RADIUS)])
        scales = np.linalg.norm(lhs, axis=0)
        coeff.append(linalg.solve(lhs/scales, rhs, assume_a="gen", check_finite=False)[0]/scales[0])
    stagger = (-1.)**modes
    center_amplitude = -4j*np.sum(stagger*coeff)
    return center_amplitude*np.exp(2j*k*(CENTER@DIRECTION))


def relative(values, reference):
    return float(np.max(abs(values-reference)) / np.max(abs(reference)))
