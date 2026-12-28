"""What radiates in each medium of a formulation, and which equations test it.

The FMM needs every formulation in one form: a list of media, each with sparse maps between
the basis functions of the elements and the unknowns. The coefficients themselves are defined
by GHOST's oracles, and ``integrity.py`` compares the two in every solve.
"""
from dataclasses import dataclass

import numpy as np
from scipy import sparse

from ghost_backend.compressed.coefficients import NativeOracle
from ghost_backend.compressed.regional_coefficients import PreparedOracle
from ghost_backend.fmm.errors import Unsupported
from ghost_backend.twod.constants import EPS

SHORT = 2e-6                # of the largest coordinate, whose rounding changes the length of such an element by 1e-10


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
    raise Unsupported('The FMM does not cover thin layers with a magnetic contrast.' if kind == 'thin' else
                      'The FMM does not cover the formulation {}.'.format(kind))


def media_of(oracle):
    if isinstance(oracle, PreparedOracle):
        return _regional_media(oracle)
    if isinstance(oracle, NativeOracle):
        return _native_media(oracle)
    raise Unsupported('The FMM does not cover {}.'.format(type(oracle).__name__))


def pinned(oracle):
    """Unknowns that GHOST fixes at zero: the current at the free ends of a sheet in TE. Their rows are the identity.

    The FMM drops their columns too, which changes no solution. GHOST's hypersingular coefficients are
    integrated by parts without the end terms, so for these columns they are not the field of a dipole layer.
    """
    return np.asarray(oracle.endpoints if getattr(oracle, 'kind', None) in ('sheet', 'sheet_dielectric') else [], int)


def special(oracle, coordinates, loose=False):
    """Unknowns at free ends, at junctions, and where the boundary condition changes: they have terms of their own.

    ``loose``: those that ``integrity.JOINTS`` is for, at free ends, at junctions, and on very short elements.
    """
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
    if loose:
        odd[place[np.repeat(np.linalg.norm(ends[1::2]-ends[::2], axis=1) < SHORT*abs(ends).max(initial=0.), 2)]] = True
    else:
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
