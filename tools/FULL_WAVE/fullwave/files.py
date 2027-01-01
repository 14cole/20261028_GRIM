"""Standalone surface readers and atomic GRIM version 2 field writer."""
from __future__ import annotations

from array import array
from dataclasses import dataclass
from math import isfinite
import json
import os
from pathlib import Path
import struct
from tempfile import NamedTemporaryFile

import numpy as np

from .topology import check


_SLAB = 32768
_XYZ = struct.Struct('=ddd')
_FACE_BYTES = 3*_XYZ.size


def _space(count,limit_bytes):
    # Lower bound for the returned float64 vertices and one block ID.
    if limit_bytes is not None and count*80>limit_bytes:
        raise ValueError("Triangle coordinates and block labels alone exceed the memory budget. "
                         "Reduce the source mesh size or increase memory_gb")


def _triangles(values):
    return np.frombuffer(values,dtype=np.float64).reshape(-1,3,3)


def _stl(path,cancel,limit):
    with path.open("rb") as stream:
        header = stream.read(84)
        if len(header)==84:
            count, = struct.unpack_from("<I",header,80)
            if 84+50*count==path.stat().st_size:
                _space(count,limit)
                shape = np.dtype([("normal","<f4",3),("vertex","<f4",(3,3)),("flags","<u2")])
                out = np.empty((count,3,3))
                for first in range(0,count,_SLAB):
                    check(cancel)
                    n = min(_SLAB,count-first)
                    rows = np.fromfile(stream,dtype=shape,count=n)
                    if len(rows)!=n:
                        raise ValueError("STL ended inside a triangle")
                    out[first:first+n] = rows['vertex']
                return out
    # Store only doubles while parsing. A list of nested Python floats
    # otherwise costs much more than the triangles and their block labels.
    vertices = array('d')
    with path.open(encoding="utf-8-sig") as text:
        start = None
        for i,line in enumerate(text):
            if not i%4096:
                check(cancel)
                _space(len(vertices)//9,limit)
            tokens = line.split()
            if not tokens:
                continue
            key = tokens[0].lower()
            if key=="facet" and start is None:
                start = len(vertices)
            elif key=="vertex" and start is not None and len(tokens)==4 and len(vertices)-start<9:
                vertices.extend(map(float,tokens[1:]))
            elif key=="endfacet" and start is not None and len(vertices)==start+9:
                start = None
            elif key not in {"solid","endsolid","outer","endloop"}:
                raise ValueError("Malformed or truncated STL triangle")
        if start is not None:
            raise ValueError("STL is missing endfacet")
    _space(len(vertices)//9,limit)
    return _triangles(vertices)


def _append(out,points,ids):
    if len(ids) not in (3,4):
        raise ValueError("Expected a triangle or a quadrilateral")
    a,b,c = points[ids[0]],points[ids[1]],points[ids[2]]
    out.extend(a+b+c)
    if len(ids)==4:
        out.extend(a+c+points[ids[3]])


def _point(tokens):
    if len(tokens)!=3:
        raise ValueError("Expected three coordinates per FACET vertex")
    x,y,z = map(float,tokens)
    if not (isfinite(x) and isfinite(y) and isfinite(z)):
        raise ValueError("Expected three finite coordinates per FACET vertex")
    # One immutable byte string per vertex. Connectivity appends its
    # bytes without a conversion or a Python float object per corner.
    return _XYZ.pack(x,y,z)


def _facet(path,cancel,limit):
    with path.open(encoding="utf-8-sig") as stream:
        first = stream.readline()
        if 'FACET FILE' in first.upper():
            return _parts(stream,cancel,limit)
        stream.seek(0)
        def data():
            for i,line in enumerate(stream):
                if not i%4096:
                    check(cancel)
                if fields:=line.partition('#')[0].split():
                    yield fields
        rows = data()
        n,m = map(int,next(rows))
        if n<3 or m<1:
            raise ValueError("Expected at least three points and one facet")
        _space(m,limit)
        points = {}
        for _ in range(n):
            i,*xyz = next(rows)
            i = int(i)
            if i in points:
                raise ValueError("Duplicate point id")
            points[i] = _point(xyz)
        coords,seen = bytearray(),set()
        for j in range(m):
            i,*ids = map(int,next(rows))
            if i in seen:
                raise ValueError("Duplicate facet id")
            seen.add(i)
            _append(coords,points,ids)
            if not j%4096:
                _space(len(coords)//_FACE_BYTES,limit)
        if next(rows,None) is not None:
            raise ValueError("Unexpected data after indexed facets")
        _space(len(coords)//_FACE_BYTES,limit)
        t = _triangles(coords)
        return t,np.zeros(len(t),int),("",)


def _parts(stream,cancel,limit):
    def count():
        check(cancel)
        value = int(next(stream).split()[0])
        if value<0:
            raise ValueError("Negative FACET count")
        return value
    coords,numbers,pieces = bytearray(),array('q'),array('q')
    names = {}
    for j in range(count()):
        name = next(stream).strip() or f"Part {j+1}"
        if count()!=0:
            raise ValueError("Export the full geometry without a FACET mirror directive")
        points = {}
        for i in range(1,count()+1):
            if not i%4096:
                check(cancel)
            points[i] = _point(next(stream).split()[:3])
        for _ in range(count()):
            part = next(stream).strip() or name
            n,corners = map(int,next(stream).split()[:2])
            if n<0 or corners not in (3,4):
                raise ValueError("Expected a nonnegative facet count and three or four corners")
            check(cancel)
            _space(len(numbers)+n*(corners-2),limit)
            index = names.setdefault(part,len(names))
            for i in range(n):
                if not i%4096:
                    check(cancel)
                values = list(map(float,next(stream).split()[:corners+1]))
                if len(values)!=corners+1 or not all(v.is_integer() for v in values):
                    raise ValueError("Expected integer corner ids and a material number")
                _append(coords,points,list(map(int,values[:-1])))
                numbers.append(int(values[-1]))
                pieces.append(index)
                if corners==4:
                    numbers.append(int(values[-1]))
                    pieces.append(index)
    check(cancel)
    if numbers and min(numbers)!=max(numbers):
        present,block = np.unique(np.asarray(numbers),return_inverse=True)
        labels = tuple(f"Material {i}" for i in present)
    else:
        present,block = np.unique(np.asarray(pieces),return_inverse=True)
        ordered = tuple(names)
        labels = tuple(ordered[i] for i in present)
    return _triangles(coords),block.reshape(-1),labels


def read_surface_blocks(path,*,cancel=None,limit_bytes=None):
    """Read a GRIM surface, with optional stop checks and a minimum storage test."""
    path = Path(path)
    check(cancel)
    try:
        match path.suffix.lower():
            case ".stl":
                t = _stl(path,cancel,limit_bytes)
                b,names = np.zeros(len(t),int),("",)
            case ".fac" | ".facet":
                t,b,names = _facet(path,cancel,limit_bytes)
            case ".exo" | ".e" | ".g" | ".gen":
                from .exodus import read_exodus
                t,b,names = read_exodus(path,cancel=cancel)
            case _:
                raise ValueError("Choose an STL, facet, or Exodus file")
    except (StopIteration,KeyError,IndexError,UnicodeError,OverflowError) as exc:
        raise ValueError(f"{path.name} has missing or unreadable mesh data") from exc
    if not len(t) or t.shape!=(len(b),3,3):
        raise ValueError("Expected a nonempty surface of triangles")
    _space(len(t),limit_bytes)
    upper,lower = np.full(3,-np.inf),np.full(3,np.inf)
    peak = 0.
    for first in range(0,len(t),_SLAB):
        check(cancel)
        a = t[first:first+_SLAB]
        if not np.isfinite(a).all():
            raise ValueError("Expected a nonempty surface with finite coordinates")
        # Avoid a reduction into three lanes for each of the vertices.
        for j in range(3):
            component = a[:,:,j]
            upper[j] = max(upper[j],component.max())
            lower[j] = min(lower[j],component.min())
        cross = np.cross(a[:,1]-a[:,0],a[:,2]-a[:,0])
        peak = max(peak,float(np.max(np.linalg.norm(cross,axis=1))))
    if not peak>1.e-14*(upper-lower).max()**2:
        raise ValueError("No triangle has appreciable area")
    check(cancel)
    return np.ascontiguousarray(t,float),b,names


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


def restore_fine(value,delta,diagnostics):
    """Undo the per-frequency linear extrapolation, where applied."""
    if (value.shape!=delta.shape or value.ndim!=4 or len(diagnostics)!=value.shape[2] or
            not np.iscomplexobj(delta) or not np.isfinite(delta).all()):
        raise ValueError("Inconsistent complex refinement data")
    fine = value.copy()
    for i,row in enumerate(diagnostics):
        scale = float(row.get('extrapolation_scale',0.))
        if not np.isfinite(scale) or scale<0.:
            raise ValueError("Invalid extrapolation coefficient")
        if scale:
            fine[:,:,i] -= scale*delta[:,:,i]
    return fine


def direct_fields(value,delta,diagnostics):
    """Reconstruct both fields before any extrapolation."""
    fine = restore_fine(value,delta,diagnostics)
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
        """Recover direct fine and coarse fields, before extrapolation."""
        if self.change_field is None:
            raise ValueError("No complex refinement data. Run with verify enabled")
        return direct_fields(self.field,self.change_field,self.diagnostics)

    def smooth_flags(self):
        """Per-sample normal displacement flags. Include both meshes when available."""
        from .smooth import flags
        result = np.empty(self.field.shape,bool)
        for i,record in enumerate(self.diagnostics):
            out = result[:,:,i]
            out[:] = flags(record,out.shape)
            if 'coarser' in record:
                out |= flags(record['coarser'],out.shape)
        return result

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
