# Adapted from GRIM_Backend/geometry/exodus.py at 6312c43428a4ee664236a4b226a226a34e881754.
# Local changes include CDF-5, native Python netCDF-4 and external storage checks.
"""The surface of an Exodus II mesh, as Cubit exports it, and its blocks.

Names and side tables follow the Exodus library (``exodusII_int.h``,
``ex_get_side_set_node_list.c``). Nodes count from 1 there. A solid element's sides
are listed with their normals outward: corners first, then the nodes between them,
then the one in the middle.
"""

import numpy as np

from .topology import check

_TRIANGLE = {3: ((0, 1, 2),), 6: ((0, 3, 5), (3, 1, 4), (5, 4, 2), (3, 4, 5))}
_QUAD = {4: ((0, 1, 2), (0, 2, 3)),
         8: ((0, 4, 7), (4, 1, 5), (5, 2, 6), (6, 3, 7), (4, 5, 6), (4, 6, 7)),
         9: tuple((8, a, b) for a, b in
                  ((0, 4), (4, 1), (1, 5), (5, 2), (2, 6), (6, 3), (3, 7), (7, 0)))}

# Elements with more nodes than one of these, such as in their middle, use the next smaller.
_TETRA = ((1, 2, 4, 5, 9, 8), (2, 3, 4, 6, 10, 9), (1, 4, 3, 8, 10, 7), (1, 3, 2, 7, 6, 5))
_WEDGE = ((1, 2, 5, 4, 7, 11, 13, 10), (2, 3, 6, 5, 8, 12, 14, 11), (1, 4, 6, 3, 10, 15, 12, 9),
          (1, 3, 2, 9, 8, 7), (4, 5, 6, 13, 14, 15))
_HEX = ((1, 2, 6, 5, 9, 14, 17, 13, 26), (2, 3, 7, 6, 10, 15, 18, 14, 25),
        (3, 4, 8, 7, 11, 16, 19, 15, 27), (1, 5, 8, 4, 13, 20, 16, 12, 24),
        (1, 4, 3, 2, 12, 11, 10, 9, 22), (5, 6, 7, 8, 17, 18, 19, 20, 23))
_PYRAMID = ((1, 2, 5, 6, 11, 10), (2, 3, 5, 7, 12, 11), (3, 4, 5, 8, 13, 12), (1, 5, 4, 10, 13, 9),
            (1, 4, 3, 2, 9, 8, 7, 6))


def _corners(sides, count):
    """Sides of corner nodes only; ``count`` is how many corners the element has."""
    return tuple(tuple(node for node in side if node <= count) for side in sides)


_SOLIDS = {
    "TET": {4: _corners(_TETRA, 4), 10: _TETRA},
    "WED": {6: _corners(_WEDGE, 6), 15: _WEDGE},
    "HEX": {8: _corners(_HEX, 8), 20: tuple(side[:8] for side in _HEX), 27: _HEX},
    "PYR": {5: _corners(_PYRAMID, 5), 13: _PYRAMID},
}
_SHELLS = ("TRI", "SHE", "QUA")
# Points, bars and beams have no skin.
_WITHOUT_SKIN = ("SPH", "CIR", "TRU", "BEA", "BAR", "EDG", "ROD", "SPR", "NUL")


def _netcdf3(path,cancel):
    """{variable: array}, {variable: elem_type} of a classic netCDF file."""
    from scipy.io import netcdf_file

    arrays, kinds = {}, {}
    with netcdf_file(path, "r", mmap=False) as stream:
        for name, variable in stream.variables.items():
            check(cancel)
            if _wanted(name):
                arrays[name] = np.array(variable[:])
                kinds[name] = getattr(variable, "elem_type", b"")
    return arrays, kinds


def _netcdf4(path,cancel):
    """The same of a netCDF-4 file, which is an HDF5 file."""
    from . import h5mesh
    try:
        return h5mesh.read(path,_wanted,cancel)
    except h5mesh.Unsupported as exc:
        reason = str(exc)
    try:
        import h5py
    except ImportError:
        raise ValueError(
            f"{path}: {reason}. Export classic netCDF Exodus or use optional h5py for this layout.") from None

    arrays, kinds = {}, {}
    with h5py.File(path, "r") as stream:
        for name in stream:
            check(cancel)
            if not _wanted(name):
                continue
            if not isinstance(stream.get(name,getlink=True),h5py.HardLink):
                raise ValueError("Only local hard links are allowed in Exodus geometry")
            variable = stream[name]
            if isinstance(variable,h5py.Dataset):
                if variable.is_virtual or variable.external:
                    raise ValueError("External storage is not allowed for Exodus data")
                arrays[name] = np.array(variable[()])
                kinds[name] = variable.attrs.get("elem_type", b"")
    return arrays, kinds


def _wanted(name):
    return name in ("coord", "coordx", "coordy", "coordz", "eb_prop1", "eb_names") or name.startswith("connect")


def _variables(path,cancel=None):
    with open(path, "rb") as stream:
        head = stream.read(8)
    try:
        if head[:4] in (b"CDF\x01", b"CDF\x02"):
            return _netcdf3(path,cancel)
        if head[:4] == b"CDF\x05":
            from .classic import read_classic
            return read_classic(path,_wanted,cancel)
        if head == b"\x89HDF\r\n\x1a\n":
            return _netcdf4(path,cancel)
    except ValueError as error:
        if str(error).startswith(str(path)):
            raise
        raise ValueError(f"{path}: this Exodus file is damaged or not complete ({error}).") from error
    except InterruptedError:
        raise
    except (OSError, TypeError, IndexError, KeyError, AssertionError) as error:
        raise ValueError(f"{path}: this Exodus file is damaged or not complete ({error}).") from error
    raise ValueError(f"{path}: this is not an Exodus II file.")


def _text(value):
    if isinstance(value, np.ndarray):
        value = value.astype("S1").tobytes()
    if isinstance(value, bytes):
        value = value.split(b"\0", 1)[0].decode("utf-8", "replace")
    return str(value).strip()


def _nodes(path, arrays):
    if "coord" in arrays:
        nodes = arrays["coord"].astype(float).T
    else:
        nodes = [arrays[name].astype(float) for name in ("coordx", "coordy", "coordz") if name in arrays]
        nodes = np.stack(nodes, axis=1) if nodes else np.zeros((0, 3))
    if nodes.ndim != 2 or nodes.shape[1] != 3:
        raise ValueError(
            f"{path}: this is a flat, two-dimensional mesh. Cubit writes one for blocks of the element "
            "type TRI or QUAD. Give the blocks the type TRISHELL3 or SHELL4, or export the mesh with "
            "\"dimension 3\".")
    return nodes


def _split(corners, count):
    """Triangles of a side with ``count`` nodes, as positions in its node list."""
    pattern = _TRIANGLE if corners == 3 else _QUAD
    return np.array(pattern[max(known for known in pattern if known <= count)])


def _numbered(rows,count,cancel=None):
    """A number per row of rising node numbers up to ``count``, the same for rows that are alike."""
    number = rows[:, 0]
    for column in rows.T[1:]:
        check(cancel)
        number = np.unique(number * (count + 1) + column, return_inverse=True)[1].reshape(-1)
    return number


def _side_numbers(groups,count,cancel=None):
    """Two numbers per side: one that sides on the same corner nodes share, and that of the surface.

    The surface of a triangle is a quad if there is one that has its three nodes: half a quad lies
    there. A triangle may be written as a quad that has one of its nodes twice.
    """
    nodes = []
    for _index, corners, sides, _solid in groups:
        check(cancel)
        found = np.full((len(sides), 4), count, dtype=np.int64)
        found[:, :corners] = np.sort(sides[:, :corners], axis=1)
        found[:, 1:][found[:, 1:] == found[:, :-1]] = count
        nodes.append(np.sort(found, axis=1))
    nodes = np.concatenate(nodes)
    own = _numbered(nodes,count,cancel)
    surface, three = own.copy(), np.flatnonzero(nodes[:, 3] == count)
    used = np.zeros(count + 1, dtype=bool)
    used[nodes[three, :3]] = True
    used[count] = False
    four = np.flatnonzero((nodes[:, 3] < count) & (np.count_nonzero(used[nodes], axis=1) >= 3))
    if len(three) and len(four):
        halves = np.concatenate([np.delete(nodes[four], corner, axis=1) for corner in range(4)])
        number = _numbered(np.concatenate([nodes[three, :3], halves]),count,cancel)
        quad = np.full(number.max() + 1, -1)
        quad[number[len(three):]] = np.tile(own[four], 4)
        found = quad[number[:len(three)]]
        surface[three[found >= 0]] = found[found >= 0]
    return own, surface


def _refuse_shared_shells(path, own, surface, block, names):
    """One surface in two blocks has no one material."""
    order = np.lexsort((block, own))
    side, of = own[order], block[order]
    twice = np.flatnonzero((side[1:] == side[:-1]) & (of[1:] != of[:-1]))
    pairs = [(of[at], of[at + 1]) for at in twice[:1]]
    # Two halves of a quad can be in two blocks, but not a half and the whole.
    whole = np.full(max(own.max(initial=0), surface.max(initial=0)) + 1, -1)
    whole[own] = block
    half = np.flatnonzero((own != surface) & (whole[surface] >= 0) & (whole[surface] != block))
    pairs += [(whole[surface[at]], block[at]) for at in half[:1]]
    if pairs:
        first, second = (names[each] for each in pairs[0])
        raise ValueError(
            f"{path}: the blocks {first} and {second} hold the same surface. Take it out of one of "
            "them, so that it has one material.")


def read_exodus(path,*,cancel=None):
    """Return ``(triangles (n, 3, 3), block number of each triangle, block names)``.

    Shell elements are the surface. Of solid elements, the sides that no other solid
    shares are; where a shell lies on such a side, the shell stands for it, so a block
    of shells on a solid gives that skin a name of its own. Shells between two solids
    are inside the body and are left out.
    """
    path = str(path)
    check(cancel)
    arrays,kinds = _variables(path,cancel)
    check(cancel)
    nodes = _nodes(path, arrays)
    ids = np.atleast_1d(arrays.get("eb_prop1", np.zeros(0, int)))
    labels = arrays.get("eb_names")
    names, shells, solids = [], [], []
    for index, number in enumerate(ids):
        check(cancel)
        label = _text(labels[index]) if labels is not None and index < len(labels) else ""
        names.append(label or f"Block {number}")
        connect = arrays.get(f"connect{index + 1}")
        if connect is None or connect.size == 0:
            continue
        kind = _text(kinds[f"connect{index + 1}"]).upper()
        family, count = kind[:3], connect.shape[-1]
        if family in _WITHOUT_SKIN or (family == "SHE" and count == 2):
            continue
        if connect.ndim != 2 or family not in _SHELLS and (
                family not in _SOLIDS or count < min(_SOLIDS[family])):
            raise ValueError(
                f"{path}: block {names[-1]} has elements of type {kind or 'unknown'} with {count} nodes, "
                "which this reader does not know. Mesh the body with triangles or quads.")
        if not np.all(np.isfinite(connect)) or connect.min() < 1 or connect.max() > len(nodes):
            raise ValueError(f"{path}: block {names[-1]} uses a node that the file does not hold.")
        connect = connect.astype(np.int64) - 1
        if family in _SHELLS:
            corners = 3 if family == "TRI" or count in (3, 6, 7) else 4
            if count < corners:
                raise ValueError(f"{path}: block {names[-1]} has elements with {count} nodes.")
            shells.append((index, corners, connect))
        else:
            known = _SOLIDS[family]
            for side in known[max(size for size in known if size <= count)]:
                corners = 3 if len(side) in (3, 6) else 4
                solids.append((index, corners, connect[:, np.array(side) - 1]))
    given = names.copy()
    for index, (name, number) in enumerate(zip(given, ids)):
        while given.count(name) > 1 or name != given[index] and name in names:
            name = f"{name} ({number})"
        names[index] = name

    groups = [(index, corners, sides, False) for index, corners, sides in shells]
    groups += [(index, corners, sides, True) for index, corners, sides in solids]
    if not groups:
        raise ValueError(
            f"{path}: this Exodus file holds no surface. In Cubit, mesh the surfaces of the body "
            "and put them in blocks before the export.")
    # One list of all sides: how many solids meet at each, and is a shell there?
    sizes = [len(group[2]) for group in groups]
    own,side = _side_numbers(groups,len(nodes),cancel)
    check(cancel)
    solid = np.repeat([group[3] for group in groups], sizes)
    block = np.repeat([group[0] for group in groups], sizes)
    _refuse_shared_shells(path, own[~solid], side[~solid], block[~solid], names)
    # Two triangles, such as the sides of two tets, stand for one solid at a quad.
    meeting = np.bincount(side, weights=solid * np.where(own == side, 1.0, 0.5))[side]
    shell_there = np.bincount(side, weights=~solid)[side] > 0
    keep = np.split(np.where(solid, (meeting == 1) & ~shell_there, meeting < 2), np.cumsum(sizes)[:-1])
    triangles, blocks = [], []
    for (index, corners, sides, _solid), used in zip(groups, keep):
        check(cancel)
        found = sides[used][:, _split(corners, sides.shape[1])].reshape(-1, 3)
        found = found[(found[:, 0] != found[:, 1]) & (found[:, 1] != found[:, 2])
                      & (found[:, 2] != found[:, 0])]
        triangles.append(nodes[found])
        blocks.append(np.full(len(found), index))
    triangles, blocks = np.concatenate(triangles), np.concatenate(blocks)
    if not np.all(np.isfinite(triangles)):
        raise ValueError(f"{path}: a node of the surface has no finite coordinates.")
    # Blocks without any skin, such as one inside the body, are of no use here.
    present, numbers = np.unique(blocks, return_inverse=True)
    return triangles, numbers.reshape(-1), tuple(names[index] for index in present)
