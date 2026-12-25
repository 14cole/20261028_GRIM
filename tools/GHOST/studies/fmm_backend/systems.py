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


def _scenes():
    """The formulations that the corner study's shapes leave out, in metres: name -> (parts, impedances, dielectrics)."""
    metal, box, wave = '2 -20 0 0 0', _duct(1., .4, .1), np.linspace(-1., 1., 81)
    bent = np.column_stack((wave, .15*np.cos(2*wave)))
    block = np.array([(-.3, -.3), (-.3, .3), (.3, .3), (.3, -.3)])
    taper, glass = '10 cosine 5 0 400 60\n', '1 3.0 -0.03 1 0\n'
    return {
        'tapered card': ([('1 -20 10 0 0', bent, False)], taper, ''),
        'tapered body': ([(metal, block[:3], False), ('2 -20 10 0 0', block[[2, 3, 0]], False)], taper, ''),
        'open metal': ([(metal, bent, False)], '', ''),
        'open impedance': ([('2 -20 10 0 0', bent, False)], taper, ''),
        'card and metal': ([(metal, box, True), ('1 -20 10 0 0', bent+[1., 1.], False)], taper, ''),
        'card on glass': ([('3 -20 0 1 0', block, True), ('1 -20 10 0 0', [(.3, .3), (1.3, .5)], False)], taper, glass),
        # GHOST's scripts/benchmark_geometries/sheet40.geo: the mesh ends in elements of 5 nm where the card meets a dense body.
        'dense bridge': ([('3 64 0 1 0', np.array([(-.12, -.022), (-.12, .032), (-.045, .032), (-.045, 0.), (-.045, -.022)]), True),
                          ('3 64 0 2 0', np.array([(.055, -.025), (.055, 0.), (.055, .028), (.115, .028), (.115, -.025)]), True),
                          ('1 128 10 0 0', np.array([(-.045, 0.), (.055, 0.)]), False)],
                         '10 constant 120 -35 0 0\n', '1 40 0 1 0\n2 2.2 -0.18 1.1 -0.015\n'),
        'film': ([('1 -20 10 0 0', bent, False)], '10 thin_dielectric 0.002 1\n', glass),
    }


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
    scenes = _scenes()
    if name in scenes:
        return build_geometry_snapshot(*parse_geometry(corners._text(*scenes[name]))), here, 'meters', 1.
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
    """Sparse (element*basis x dof) matrix from (element ids, node->dof, weight), one weight per element or per basis function."""
    width = len(mesh.elements[0].node_ids)
    ids = np.array([e.node_ids for e in mesh.elements])
    rows, cols, values = [], [], []
    for elements, node_to_dof, weight in entries:
        elements = np.asarray(elements, int)
        dofs = node_to_dof[ids[elements]]
        weight = np.asarray(weight, complex)
        w = np.broadcast_to(weight if weight.ndim == 2 else weight.reshape(-1, 1), dofs.shape)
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
    corner = np.array([e.node_ids for e in mesh.elements])

    def nodal(offset, nodes, keep=None):
        out = np.full(nn, -1, int)
        out[nodes] = offset+np.arange(len(nodes))
        if keep is not None:
            out[np.asarray(nodes)[~keep]] = -1
        return out

    for rid, indices in layout['region_ifaces'].items():
        charge, dipole, trace, flux, uneven = [], [], [], [], []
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
                trace.append((face['eids'], nodal(offset, face['nodes'], pec), 1.))
                flux.append((face['eids'], nodal(offset, face['nodes'], ~pec), 1.))
                each = np.asarray(face['robin_alpha_elements'])[face['eids']]
                if np.any(each):
                    others, weight = nodal(offset, face['nodes'], ~pec), each
                    if any((source, rid) in gamma for source in indices):
                        # GHOST weights D with a node's mean impedance, but S element by element.
                        mean = np.zeros(nn, complex)
                        mean[face['nodes']] = alpha
                        weight = mean[corner[face['eids']]]
                        rest = np.where(others[corner[face['eids']]] >= 0, each[:, None]-weight, 0.)
                        if np.any(abs(rest) > 1e-14*abs(each).max()):
                            uneven.append((face['eids'], others, rest))
                    trace.append((face['eids'], others, weight))
            else:
                minus = rid == face['r_m']
                trace.append((face['eids'], nodal(dofs[mi, 'plus'][0], face['nodes']), 1. if minus else -1.))
                flux.append((face['eids'], nodal(dofs[mi, 'minus'][0], face['nodes']),
                             1. if minus else -_inverse_beta(layout, face, pol)))
        k = complex(layout['region_props'][rid]['k'])
        media.append(Medium(k, *(_maps(mesh, m, n) for m in (charge, dipole, trace, flux))))
        if uneven:                          # what S lacks where an impedance varies along the body
            media.append(Medium(k, *(_maps(mesh, m, n) for m in (charge, [], uneven, []))))
    return media


def _native_media(oracle):
    mesh, nn, n, kind = oracle.mesh, oracle.nn, oracle.n, oracle.kind
    everywhere, first = np.arange(len(mesh.elements)), np.arange(nn)
    make = lambda *entries: _maps(mesh, [(everywhere, m, w) for m, w in entries], n)
    k0, free = complex(oracle.k0), np.where(np.isin(first, pinned(oracle)), -1, first)
    if kind == 'dielectric':
        second = first+nn
        return [Medium(k0, make((first, 1j*oracle.k0)), make((first, 1.)), make((first, 1.)), make((second, -1.))),
                Medium(complex(oracle.k1), make((second, 1.)), make(), make((first, -1.)), make((second, oracle.factor)))]
    if kind == 'robin':
        metal, other = np.where(oracle.pec_nodes, first, -1), np.where(oracle.pec_nodes, -1, first)
        return [Medium(k0, make((first, 1.)), make(), make((metal, 1.), (other, oracle.alpha)), make((other, 1.)))]
    if kind == 'sheet':
        from ghost_backend.twod.formulations.sheet import coupling_weight
        main, second = make((free, 1.)), make()
        if oracle.combination is not None:              # closed conductors beside the sheets radiate with both potentials
            second = main @ sparse.diags(oracle.combination['node_sigma']*coupling_weight(oracle.pol, oracle.k0))
        return [Medium(k0, main, second.tocsr(), main, make()) if oracle.pol == 'TM' else
                Medium(k0, second.tocsr(), main, make(), make((free, -1.)))]
    if kind == 'thin' and oracle.B == 0:
        return [Medium(k0, make((first, oracle.coefficient)), make(), make((first, 1.)), make())]
    if kind == 'sheet_dielectric':
        mixed = oracle.mixed
        rows, columns = sparse.diags(mixed.row_scale), sparse.diags(mixed.col_scale)
        solid, second = mixed.region >= 0, np.full(nn, -1, int)
        second[mixed.body] = np.arange(nn, n)
        tests = np.where(mixed.derivative[:nn], -1, free), np.where(mixed.derivative[:nn], free, second)
        scaled = lambda m, by: (m @ by).tocsr()
        media = [Medium(k0, scaled(make((free, 1.)) @ sparse.diags(np.r_[mixed.s, np.zeros(n-nn)]), columns),
                        scaled(make((free, 1.)) @ sparse.diags(np.r_[mixed.d, np.zeros(n-nn)]), columns),
                        scaled(make((tests[0], 1.)), rows), scaled(make((tests[1], -1.)), rows))]
        owner = np.array([mixed.region[e.node_ids[0]] if e.seg_type == 3 else -1 for e in mesh.elements])
        for index, (_, k, ratio) in enumerate(mixed.components):
            part = lambda target, weight, by: scaled(_maps(mesh, [(np.flatnonzero(owner == index), target, weight)], n), by)
            media.append(Medium(complex(k), part(second, 1., columns), make(),
                                part(np.where(solid, first, -1), -1., rows), part(second, ratio, rows)))
        return media
    raise NotImplementedError('The study does not cover thin layers with a magnetic contrast.' if kind == 'thin' else
                              'The study does not cover the formulation {}.'.format(kind))


def media_of(oracle):
    if isinstance(oracle, PreparedOracle):
        return _regional_media(oracle)
    if isinstance(oracle, NativeOracle):
        return _native_media(oracle)
    raise NotImplementedError(type(oracle).__name__)


def pinned(oracle):
    """Unknowns that GHOST fixes at zero: the current at the free ends of a sheet in TE. Their rows are the identity.

    The study drops their columns too, which changes no solution. GHOST's hypersingular coefficients are
    integrated by parts without the end terms, so for these columns they are not the field of a dipole layer.
    """
    return np.asarray(oracle.endpoints if getattr(oracle, 'kind', None) in ('sheet', 'sheet_dielectric') else [], int)


def special(oracle, coordinates, changes=True):
    """Unknowns at free ends, at junctions, and where the boundary condition ``changes``: they have terms of their own."""
    mesh, mark = oracle.mesh, np.zeros((len(oracle.mesh.elements), 3), complex)
    if isinstance(oracle, PreparedOracle):
        for i, face in enumerate(oracle.layout['ifaces']):
            mark[face['eids'], 0], mark[face['eids'], 1] = i, np.asarray(face['robin_alpha_elements'])[face['eids']]
    elif oracle.infos:
        mark[:] = [(i.seg_type, i.robin_impedance or 0., i.plus_region) for i in oracle.infos]
    ends = np.array([mesh.nodes[n].xy for e in mesh.elements for n in e.node_ids[:2]], float)
    _, place = np.unique(np.round(np.concatenate((ends, coordinates)), 12), axis=0, return_inverse=True)
    place, at = place.ravel()[:len(ends)], place.ravel()[len(ends):]
    count, first = np.bincount(place, minlength=place.max()+1), np.empty((max(place.max(), at.max())+1, 3), complex)
    first[place] = np.repeat(mark, 2, axis=0)
    odd = np.zeros(len(first), bool)
    odd[:len(count)] = (count != 2) & (count > 0)
    if changes:
        odd[place[(first[place] != np.repeat(mark, 2, axis=0)).any(1)]] = True
    return np.flatnonzero(odd[at])


def exact(oracle, rows, columns):
    """[GHOST's coefficients], one block per polarization of the oracle, less the columns of ``pinned`` unknowns."""
    value, result = oracle.get_with_error(rows, columns), []
    for source, (block, *_) in zip(getattr(oracle, 'oracles', (oracle,)), value if isinstance(value, list) else [value]):
        fixed = np.flatnonzero(np.isin(columns, pinned(source)))
        if len(fixed):
            block = np.array(block)
            block[:, fixed] *= np.asarray(rows)[:, None] == np.asarray(columns)[fixed]
        result.append(block)
    return result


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


def capture(name, frequency, polarization, degree=1, density=20, threads=4, coarsening=None):
    """Return the System GHOST would solve; no matrix entry is evaluated.

    ``coarsening`` makes the first mesh of GHOST's Automatic mode (8, or 4 for a coarsely drawn body) in place of ``density``.
    """
    snapshot, directory, units, size = geometry(name)
    found, mode = {}, 'global' if coarsening is None else 'local'
    snapshot = (specified_mesh_snapshot(snapshot, dict(panels_per_wavelength=density)) if coarsening is None else
                dict(snapshot, _2d_hp_coarsening=float(coarsening), _2d_hp_refinements={}))

    def intercept(oracle, xy):
        mesh = oracle.oracles[0].mesh if hasattr(oracle, 'oracles') else oracle.mesh
        found['oracle'] = oracle
        found['radius'] = hmatrix.support_radius(mesh, xy)
        return _Stub(oracle, xy, found['radius']), None

    def stop(mesh, matrix, k0, angles, rhs_builder, diagnostics, label, **kwargs):
        found.update(mesh=mesh, k0=k0, rhs=rhs_builder, kwargs=kwargs, matrix=matrix)
        raise _Captured()

    # Only the callables below differ from a normal explicit Compressed run.
    with study_scope(degree=degree, threads=threads, mesh_strategy=mode), \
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
        matrix[rows[0]:rows[-1]+1, cols[0]:cols[-1]+1] = exact(system.oracle, rows, cols)[0]
    with ThreadPoolExecutor(threads) as pool:
        list(pool.map(fill, [(r, c) for c in blocks for r in blocks]))
    return matrix
