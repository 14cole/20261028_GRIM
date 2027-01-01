"""Standalone surface readers and atomic GRIM version 2 field writer."""
from __future__ import annotations

from dataclasses import dataclass
import json
import os
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile

import numpy as np


def _stl(path):
    with path.open("rb") as stream:
        header = stream.read(84)
        if len(header) == 84:
            count, = struct.unpack_from("<I", header, 80)
            if 84 + 50*count == path.stat().st_size:
                rows = np.fromfile(stream, dtype=[("normal", "<3f4"), ("vertex", "<f4", (3, 3)),
                                                  ("flags", "<u2")], count=count)
                if len(rows) != count:
                    raise ValueError("STL ended inside a triangle")
                return rows["vertex"].astype(float)
    vertices = []
    with path.open(encoding="utf-8-sig") as text:
        facet = None
        for line in text:
            tokens = line.split()
            if not tokens:
                continue
            key = tokens[0].lower()
            if key == "facet" and facet is None:
                facet = []
            elif key == "vertex" and facet is not None and len(tokens) == 4:
                facet.append(list(map(float, tokens[1:])))
            elif key == "endfacet" and facet is not None and len(facet) == 3:
                vertices.append(facet)
                facet = None
            elif key not in {"solid", "endsolid", "outer", "endloop"}:
                raise ValueError("Malformed or truncated STL triangle")
        if facet is not None:
            raise ValueError("STL is missing endfacet")
    return np.asarray(vertices, float)


def _split(points, ids):
    if len(ids) not in (3, 4):
        raise ValueError("Expected a triangle or a quadrilateral")
    yield [points[i] for i in ids[:3]]
    if len(ids) == 4:
        yield [points[ids[i]] for i in (0, 2, 3)]


def _facet(path):
    with path.open(encoding="utf-8-sig") as stream:
        first = stream.readline()
        if 'FACET FILE' in first.upper():
            return _parts(stream)
        stream.seek(0)
        rows = (s for line in stream if (s := line.partition('#')[0].split()))
        n, m = map(int, next(rows))
        points = {}
        for _ in range(n):
            i, x, y, z = next(rows)
            if int(i) in points:
                raise ValueError("Duplicate point id")
            points[int(i)] = [float(x), float(y), float(z)]
        t, seen = [], set()
        for _ in range(m):
            i, *ids = map(int, next(rows))
            if i in seen:
                raise ValueError("Duplicate facet id")
            seen.add(i)
            t.extend(_split(points, ids))
        if next(rows, None) is not None:
            raise ValueError("Unexpected data after indexed facets")
        return np.asarray(t, float), np.zeros(len(t), int), ("",)


def _parts(stream):
    def count():
        return int(next(stream).split()[0])
    triangles, numbers, pieces, names = [], [], [], []
    for j in range(count()):
        name = next(stream).strip() or f"Part {j+1}"
        if count() != 0:
            raise ValueError("Export the full geometry without a FACET mirror directive")
        points = {}
        for i in range(1, count()+1):
            x, y, z, *_ = next(stream).split()
            points[i] = [float(x), float(y), float(z)]
        for _ in range(count()):
            part = next(stream).strip() or name
            n, corners = map(int, next(stream).split()[:2])
            if part not in names:
                names.append(part)
            for _ in range(n):
                values = list(map(float, next(stream).split()[:corners+1]))
                if len(values) != corners+1 or not all(v.is_integer() for v in values):
                    raise ValueError("Expected integer corner ids and a material number")
                for tri in _split(points, list(map(int, values[:-1]))):
                    triangles.append(tri)
                    numbers.append(int(values[-1]))
                    pieces.append(names.index(part))
    if len(set(numbers)) > 1:
        present, block = np.unique(numbers, return_inverse=True)
        labels = tuple(f"Material {i}" for i in present)
    else:
        present, block = np.unique(pieces, return_inverse=True)
        labels = tuple(names[i] for i in present)
    return np.asarray(triangles, float), block.reshape(-1), labels


def read_surface_blocks(path):
    """Return triangle coordinates, integer block index and ordered names."""
    path = Path(path)
    try:
        match path.suffix.lower():
            case ".stl":
                t = _stl(path)
                b, names = np.zeros(len(t), int), ("",)
            case ".fac" | ".facet":
                t, b, names = _facet(path)
            case ".exo" | ".e" | ".g" | ".gen":
                from .exodus import read_exodus
                t, b, names = read_exodus(path)
            case _:
                raise ValueError("Choose an STL, facet, or Exodus file")
    except (StopIteration, KeyError, IndexError, UnicodeError) as exc:
        raise ValueError(f"{path.name} has missing or unreadable mesh data") from exc
    if not len(t) or t.shape != (len(b), 3, 3) or not np.all(np.isfinite(t)):
        raise ValueError("Expected a nonempty surface with finite coordinates")
    area = np.linalg.norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0]), axis=1)
    if not area.max() > 1e-14*np.ptp(t.reshape(-1, 3), axis=0).max()**2:
        raise ValueError("No triangle has appreciable area")
    return np.ascontiguousarray(t, float), b, names


def axis(values, name):
    a = np.atleast_1d(np.asarray(values))
    if (a.ndim!=1 or not len(a) or a.dtype.kind not in 'iuf' or not np.isfinite(a).all()
            or isinstance(values,(list,tuple)) and any(isinstance(x,(bool,np.bool_)) for x in values)):
        raise ValueError(f"{name} must be a nonempty list of finite numbers")
    return np.asarray(a,float)


def frame(azimuth, elevation):
    """Pairwise, with broadcasting. Returns (look,3) and (look,2,3) in V,H order."""
    az, el = np.broadcast_arrays(axis(azimuth, 'azimuth'), axis(elevation, 'elevation'))
    a, e = np.deg2rad(az), np.deg2rad(el)
    r = np.column_stack([np.cos(e)*np.cos(a), np.cos(e)*np.sin(a), np.sin(e)])
    h = np.column_stack([-np.sin(a), np.cos(a), np.zeros_like(a)])
    return r, np.stack([np.cross(h, r), h], axis=1)


def direct_fields(value,delta,diagnostics):
    """Undo the per-frequency linear extrapolation, where applied."""
    if (value.shape!=delta.shape or value.ndim!=4 or len(diagnostics)!=value.shape[2] or
            not np.iscomplexobj(delta) or not np.isfinite(delta).all()):
        raise ValueError("Inconsistent complex refinement data")
    fine = value.copy()
    for i,row in enumerate(diagnostics):
        scale = float(row.get('extrapolation_scale',0.))
        if not np.isfinite(scale) or scale<0.:
            raise ValueError("Invalid volume extrapolation coefficient")
        if scale:
            fine[:,:,i] -= scale*delta[:,:,i]
    return fine,fine-delta


CHANNELS = ('VV','HH','VH','HV')


def conventions(transmitter):
    mode = 'monostatic' if transmitter is None else 'bistatic'
    return dict(
        time_convention="exp(+jwt)", polarization_basis="earth V/H",
        phase_reference="origin=(0,0,0) vehicle frame, convention=exp(+jwt), "
                        f"radar earth-frame V/H {mode} amplitude",
        amplitude_convention="F physical far-field amplitude; sigma_3d=4*pi*|F|^2")


@dataclass
class Result:
    azimuths: np.ndarray
    elevations: np.ndarray
    frequencies: np.ndarray
    field: np.ndarray
    diagnostics: list
    transmitter: tuple | None = None
    change_db: np.ndarray | None = None
    change_field: np.ndarray | None = None

    @property
    def sigma(self):
        return 4*np.pi*np.abs(self.field)**2

    def comparison(self):
        """Recover direct fine and coarse fields, before volume extrapolation."""
        if self.change_field is None:
            raise ValueError("No complex refinement data. Run with verify enabled")
        return direct_fields(self.field,self.change_field,self.diagnostics)

    def require_agreement(self, control, cancel=None):
        """Check the stored magnitudes against a separate coherent control."""
        from .agreement import assess
        return assess(control,self.azimuths,self.elevations,self.frequencies,
                      self.transmitter,self.field,cancel=cancel)

    def save(self, path, cancel=None, *, require_agreement=None):
        """Commit the complete archive by one same-directory rename."""
        expected = (len(self.azimuths), len(self.elevations), len(self.frequencies), 4)
        if self.field.shape != expected or not np.iscomplexobj(self.field) or not np.isfinite(self.field).all():
            raise ValueError("Refusing to save incomplete or nonfinite fields")
        path = Path(path)
        if path.suffix.lower() != ".grim":
            raise ValueError("The output filename must end with .grim")
        mode = 'monostatic' if self.transmitter is None else 'bistatic'
        units = dict(azimuth="deg", elevation="deg", frequency="GHz", rcs_log_unit="dBsm",
                     rcs_linear_quantity="sigma_3d", angular_coordinate_system="conic")
        payload = dict(azimuths=self.azimuths, elevations=self.elevations,
                       frequencies=self.frequencies, polarizations=CHANNELS,
                       rcs_complex=self.field, storage_kind="complex", storage_domain="raw_field",
                       grim_format_version=np.int16(2), units=json.dumps(units),
                       rcs_domain="complex_amplitude", power_domain="linear_rcs",
                       history=f"FULL_WAVE 3-D {mode}, receive polarization first",
                       **conventions(self.transmitter),
                       raw_complex_amplitude_preserved=True,
                       complex_field_domain="coherent_radar_frame_far_field_amplitude",
                       full_wave_mode=mode, full_wave_diagnostics_json=json.dumps(self.diagnostics, allow_nan=False))
        if require_agreement is not None:
            from .agreement import distinct
            distinct(path,require_agreement)
            scores = self.require_agreement(require_agreement,cancel)
            payload['full_wave_agreement_json'] = json.dumps(scores,allow_nan=False)
        if self.change_db is not None:
            if self.change_db.shape!=expected or not np.isfinite(self.change_db).all():
                raise ValueError("Invalid per-sample refinement change")
            payload['full_wave_change_db'] = self.change_db
            payload['full_wave_change_definition'] = 'fine minus coarse dB before extrapolation, signed'
        if self.change_field is not None:
            if (self.change_db is None or self.change_field.shape!=expected or
                    not np.iscomplexobj(self.change_field) or not np.isfinite(self.change_field).all()):
                raise ValueError("Invalid complex refinement change")
            payload['full_wave_change_complex'] = self.change_field
            payload['full_wave_change_complex_definition'] = 'fine minus coarse F in meters before extrapolation'
        if self.transmitter is not None:
            payload['transmitter_az_el_deg'] = np.asarray(self.transmitter, float)
        tmp = None
        try:
            if cancel and cancel():
                raise InterruptedError("Canceled before writing")
            with NamedTemporaryFile(dir=path.parent, delete=False, suffix='.tmp') as stream:
                tmp = stream.name
                # NumPy writes non-file streams in bounded blocks. Check
                # between them as well as between arrays for long sweeps.
                from zipfile import ZipFile
                class Interruptible:
                    def __init__(self,destination):
                        self.destination = destination
                    def write(self,buffer):
                        if cancel and cancel():
                            raise InterruptedError("Canceled while writing")
                        return self.destination.write(buffer)
                with ZipFile(stream,'w',allowZip64=True) as archive:
                    for key,value in payload.items():
                        with archive.open(key+'.npy','w',force_zip64=True) as target:
                            np.lib.format.write_array(Interruptible(target),np.asarray(value),allow_pickle=False)
                stream.flush()
                os.fsync(stream.fileno())
            if cancel and cancel():
                raise InterruptedError("Canceled before publishing result")
            os.replace(tmp, path)
            tmp = None
        finally:
            if tmp is not None:
                Path(tmp).unlink(missing_ok=True)
