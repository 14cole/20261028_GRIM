"""Capture GHOST's own 2-D systems so every method solves identical equations.

``capture`` runs the normal monostatic entry point up to the linear solve and
stops there. It returns the exact coefficient oracle, the incident-field
builder and the far-field projection that the production solver would use, plus
the regional source/test description that a fast multipole operator needs.
"""
from contextlib import contextmanager
from dataclasses import dataclass, field
import os
from pathlib import Path
import sys
from unittest.mock import patch

import numpy as np
from scipy import sparse

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from ghost_backend.compressed import hmatrix, runtime
from ghost_backend.compressed.coefficients import NativeOracle
from ghost_backend.compressed.regional_coefficients import PreparedOracle
from ghost_backend.execution import cpu
from ghost_backend.execution.options import execution_scope
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.runs.controls import specified_mesh_snapshot
from ghost_backend.runs.inputs import load_geometry_snapshot
from ghost_backend.twod import solver
from ghost_backend.twod.constants import C0, EPS

GEOMETRIES = 'ghost_backend/geometry/geometries/'


def _outline(points, segment, tables, title):
    chords = ''.join('{:.12g} {:.12g} {:.12g} {:.12g}\n'.format(*p, *q)
                     for p, q in zip(points, np.roll(points, -1, axis=0)))
    return build_geometry_snapshot(*parse_geometry(
        'Title: {}\nSegment: body\nproperties: {}\n{}{}'.format(title, segment, chords, tables)))


EMPTY = 'IBCS_Resistances:\n\nDielectrics:\n'


def _clockwise(count):
    return np.pi - 2*np.pi*np.arange(count)/count


def _kite(scale=1.):
    t = _clockwise(900)
    return scale*np.column_stack((np.cos(t)+.65*np.cos(2*t)-.65, 1.5*np.sin(t)))


def _duct(length=2., width=.6, wall=.06):
    """Open-ended rectangular duct drawn as one closed PEC outline (an inlet)."""
    outer, inner = width/2+wall, width/2
    return np.array([(0, -outer), (0, outer), (length, outer), (length, inner), (wall, inner),
                     (wall, -inner), (length, -inner), (length, -outer)], float)


def geometry(name):
    """(snapshot, material directory, units, characteristic half size in metres)."""
    here = str(ROOT)
    if name == 'kite':
        return _outline(_kite(), '2 -20 0 0 0', EMPTY, 'kite'), here, 'meters', 1.5
    if name == 'duct':
        return _outline(_duct(), '2 -20 0 0 0', EMPTY, 'duct'), here, 'meters', 1.05
    if name == 'glass':
        # A penetrable low-loss body: exterior and interior media both radiate.
        return (_outline(_kite(.6), '3 -20 0 1 0', 'IBCS_Resistances:\n\nDielectrics:\n1 3.0 -0.03 1 0\n',
                         'glass'), here, 'meters', .9)
    if name == 'airfoil':
        snapshot, directory = load_geometry_snapshot(str(ROOT/'ghost_backend/airfoil.geo'), {})
        return snapshot, directory, 'inches', 5.9*.0254
    corners = _corner_study()
    if name in corners.SHAPES:          # its sharp bodies, sheets and tapered impedances
        return (*corners.load(name), 1.)
    raise ValueError('Unknown study geometry: ' + name)


def _corner_study():
    folder = str(Path(__file__).resolve().parents[1]/'corner_grading')
    if folder not in sys.path:
        sys.path.append(folder)
    import corners
    return corners


class _Captured(Exception):
    pass


class _Stub:
    """Stands in for the operator between assembly and the field solve."""
    compressed_operator = True
    reserved_partner_bytes = 0

    def __init__(self, oracle, coordinates, radius):
        self.oracle, self.coordinates, self.radius = oracle, coordinates, radius
        self.evidence = {}
        self.shape = (oracle.n, oracle.n)

    def __len__(self):
        return self.oracle.n


@dataclass
class Medium:
    """u = S(charge x) + D(dipole x); rows test u with ``trace`` and dn u with ``flux``.

    Each sparse map takes (element, local basis) coefficients to unknowns, so
    a medium's contribution is Test^T G_k Source over its own boundary only.
    """
    k: complex
    charge: sparse.csr_matrix
    dipole: sparse.csr_matrix
    trace: sparse.csr_matrix
    flux: sparse.csr_matrix


@dataclass
class System:
    name: str
    frequency: float
    polarization: str
    oracle: object
    coordinates: np.ndarray
    radius: np.ndarray
    k0: float
    media: list
    rhs: object
    project: object
    size: float
    options: dict = field(default_factory=dict)

    @property
    def n(self):
        return self.oracle.n

    @property
    def ka(self):
        return self.k0*self.size


def _maps(mesh, entries, n):
    """Sparse (element*basis x dof) matrix from (element ids, node->dof, weight)."""
    width = len(mesh.elements[0].node_ids)
    ids = np.array([e.node_ids for e in mesh.elements])
    rows, cols, values = [], [], []
    for elements, node_to_dof, weight in entries:
        elements = np.asarray(elements, int)
        dofs = node_to_dof[ids[elements]]
        w = np.broadcast_to(np.asarray(weight, complex).reshape(-1, 1), dofs.shape)
        keep = dofs >= 0
        rows.append((elements[:, None]*width+np.arange(width))[keep])
        cols.append(dofs[keep]); values.append(w[keep])
    shape = (len(mesh.elements)*width, n)
    if not rows:
        return sparse.csr_matrix(shape, dtype=complex)
    return sparse.coo_matrix((np.concatenate(values), (np.concatenate(rows), np.concatenate(cols))),
                             shape=shape).tocsr()


def _regional_media(oracle):
    from ghost_backend.twod.formulations.combined_regions import _source_columns, couplings
    from ghost_backend.twod.formulations.regions import _inverse_beta
    mesh, layout, n = oracle.mesh, oracle.layout, oracle.n
    interfaces, dofs, nn = layout['ifaces'], layout['dof_map'], len(mesh.nodes)
    gamma = couplings(mesh, layout)
    pol, media = layout['polarization'], []

    def nodal(offset, nodes, keep=None):
        out = np.full(nn, -1, int)
        out[nodes] = offset+np.arange(len(nodes))
        if keep is not None:
            out[np.asarray(nodes)[~keep]] = -1
        return out

    for rid, indices in layout['region_ifaces'].items():
        charge, dipole, trace, flux = [], [], [], []
        for mi in indices:
            face = interfaces[mi]
            side = 'minus' if face['r_m'] == rid else 'plus'
            offset, _ = dofs[mi, side]
            charge.append((face['eids'], nodal(offset, face['nodes']), 1.))
            if (mi, rid) in gamma:
                dipole.append((face['eids'], _source_columns(layout, mi, rid, np.arange(n), nn),
                               gamma[mi, rid]))
            if face['r_m'] < 0 or face['r_p'] < 0:
                alpha = np.asarray(face['robin_alpha'])
                pec = abs(alpha) <= EPS if pol == 'TM' else np.zeros(len(alpha), bool)
                if np.any(~pec) and np.ptp(alpha[~pec].real)+np.ptp(alpha[~pec].imag) > 0:
                    raise NotImplementedError('Tapered or zoned impedances are outside this study.')
                trace.append((face['eids'], nodal(offset, face['nodes'], pec), 1.))
                flux.append((face['eids'], nodal(offset, face['nodes'], ~pec), 1.))
                if np.any(~pec) and abs(alpha[~pec][0]) > EPS:
                    trace.append((face['eids'], nodal(offset, face['nodes'], ~pec), alpha[~pec][0]))
            else:
                minus = rid == face['r_m']
                trace.append((face['eids'], nodal(dofs[mi, 'plus'][0], face['nodes']), 1. if minus else -1.))
                flux.append((face['eids'], nodal(dofs[mi, 'minus'][0], face['nodes']),
                             1. if minus else -_inverse_beta(layout, face, pol)))
        media.append(Medium(complex(layout['region_props'][rid]['k']),
                            *(_maps(mesh, m, n) for m in (charge, dipole, trace, flux))))
    return media


def _native_media(oracle):
    if oracle.kind != 'dielectric':
        raise NotImplementedError('The study covers conductors, coatings and dielectric bodies.')
    mesh, nn = oracle.mesh, oracle.nn
    everywhere, first = np.arange(len(mesh.elements)), np.arange(nn)
    second = first+nn
    make = lambda *entries: _maps(mesh, [(everywhere, m, w) for m, w in entries], oracle.n)
    return [Medium(complex(oracle.k0), make((first, 1j*oracle.k0)), make((first, 1.)),
                   make((first, 1.)), make((second, -1.))),
            Medium(complex(oracle.k1), make((second, 1.)), make(),
                   make((first, -1.)), make((second, oracle.factor)))]


def media_of(oracle):
    if isinstance(oracle, PreparedOracle):
        return _regional_media(oracle)
    if isinstance(oracle, NativeOracle):
        return _native_media(oracle)
    raise NotImplementedError(type(oracle).__name__)


@contextmanager
def study_scope(density=None, degree=1, threads=4, **options):
    settings = dict(basis_order=degree, mesh_strategy='global', factorization='compressed',
                    assembly_threads=threads, blas_threads=threads, angle_batch_size=256,
                    rhs_compression='off')
    settings.update(options)
    with patch.dict(os.environ, GHOST_2D_MIRROR_LU='0', GHOST_HMATRIX_MIN_UNKNOWNS='1'):
        # Production solves own validated kernel tables; so does the study.
        with execution_scope(settings, limit_blas=True), cpu._STATE.override(cpu.CPUState(kernel_only=True)):
            yield


def capture(name, frequency, polarization, degree=1, density=20, threads=4):
    """Return the System GHOST would solve; no matrix entry is evaluated."""
    snapshot, directory, units, size = geometry(name)
    snapshot = specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=density))
    found = {}

    def intercept(oracle, xy):
        mesh = oracle.oracles[0].mesh if hasattr(oracle, 'oracles') else oracle.mesh
        found['oracle'] = oracle
        found['radius'] = hmatrix.support_radius(mesh, xy)
        return _Stub(oracle, xy, found['radius']), None

    def stop(mesh, matrix, k0, angles, rhs_builder, diagnostics, label, **kwargs):
        found.update(mesh=mesh, k0=k0, rhs=rhs_builder, kwargs=kwargs, matrix=matrix)
        raise _Captured()

    # Only the callables below differ from a normal explicit Compressed run.
    with study_scope(degree=degree, threads=threads), \
            patch.object(runtime, 'hierarchical', intercept), patch.object(solver, '_solve_fields', stop):
        try:
            solver.solve_monostatic_rcs_2d_single_polarization(snapshot, [frequency], [0.],
                polarization, material_base_dir=directory, geometry_units=units, max_panels=200000)
        except _Captured:
            pass
    if 'rhs' not in found:
        raise RuntimeError('The solver did not reach its compressed field solve.')
    oracle, mesh, kwargs, k0 = found['oracle'], found['mesh'], found['kwargs'], float(found['k0'])

    def project(solution, angles, chunk=256):
        """Monostatic complex amplitude, through the production projection."""
        result = np.empty(len(angles), complex)
        angles = np.asarray(angles, float)
        for start in range(0, len(angles), chunk):
            part = slice(start, start+chunk)
            x, observe = solution[:, part], angles[part]
            builder = kwargs.get('density_builder')
            density_ = x[:len(mesh.nodes)] if builder is None else builder(x)
            field_ = solver._farfield_linear_density_many(mesh, density_, k0, observe,
                kwargs.get('potential', 'SLP'), element_mask=kwargs.get('element_mask'),
                projection='matched', order=kwargs.get('order', 8))
            if kwargs.get('second_potential') is not None:
                second = kwargs.get('second_density_builder')
                density_ = x[len(mesh.nodes):] if second is None else second(x)
                field_ = field_ + solver._farfield_linear_density_many(mesh, density_, k0, observe,
                    kwargs['second_potential'], element_mask=kwargs.get('second_element_mask'),
                    projection='matched', order=kwargs.get('order', 8))
            result[part] = field_
        return result

    return System(name, frequency, polarization, oracle, found['matrix'].coordinates, found['radius'],
                  k0, media_of(oracle), lambda angles: np.asarray(found['rhs'](np.asarray(angles, float))),
                  project, size)


def dense_matrix(system, threads=4):
    """Every coefficient from the exact oracle, in bounded tiles."""
    from concurrent.futures import ThreadPoolExecutor
    n, width = system.n, 512
    matrix = np.empty((n, n), complex, order='F')
    blocks = [np.arange(s, min(n, s+width)) for s in range(0, n, width)]

    def fill(pair):
        rows, cols = pair
        matrix[rows[0]:rows[-1]+1, cols[0]:cols[-1]+1] = system.oracle.get(rows, cols)
    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(fill, [(r, c) for c in blocks for r in blocks]))
    return matrix
