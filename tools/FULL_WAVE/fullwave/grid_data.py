"""Budget NPZ constitutive data before allocating it, once per file and property."""
from __future__ import annotations

from dataclasses import dataclass
from math import prod
from pathlib import Path
import zipfile
import zlib

import numpy as np

from .topology import check


AXES = ('x_m','y_m','z_m')
CHUNK = 1 << 20
ERRORS = (KeyError, EOFError, zipfile.BadZipFile, zlib.error, NotImplementedError, RuntimeError)


@dataclass(frozen=True)
class Layout:
    shape: tuple
    fortran: bool
    dtype: np.dtype
    crc: int

    @property
    def size(self):
        return prod(self.shape)


def array_layout(stream,entry):
    """Validate a scalar or array header against a ZIP member before allocation."""
    fmt = np.lib.format
    version = fmt.read_magic(stream)
    if version not in ((1,0),(2,0),(3,0)):
        raise ValueError("Unknown NumPy version for a grid array")
    # Check before asking the NumPy reader to obtain the whole header.
    first = stream.tell()
    length = 2 if version==(1,0) else 4
    if int.from_bytes(stream.read(length),'little')>10000:
        raise ValueError("Unexpectedly large NumPy array header")
    stream.seek(first)
    read = fmt.read_array_header_1_0 if length==2 else fmt.read_array_header_2_0
    # Numeric dtypes have ASCII descriptions in both v2 and v3.
    shape,fortran,dtype = read(stream)
    info = Layout(shape,fortran,dtype,entry.CRC)
    if (dtype.hasobject or dtype.itemsize<1 or any(n<1 for n in shape) or
            entry.file_size-stream.tell()!=info.size*dtype.itemsize):
        raise ValueError("NumPy dimensions or dtype disagree with the stored array size")
    return info


def _layout(stream,entry,coordinate):
    info = array_layout(stream,entry)
    shape,dtype = info.shape,info.dtype
    if coordinate:
        if len(shape)!=1 or dtype.kind not in 'iuf':
            raise ValueError("Supply real numeric property coordinates in meters")
    elif dtype.kind not in 'iufc':
        raise ValueError("Supply numeric grid values for the material law")
    if not shape:
        raise ValueError("Missing material grid dimensions")
    return info


def _stream(source, layout, coordinate, cancel):
    """Convert directly to the destination dtype in cancellable chunks."""
    check(cancel)
    size = layout.size
    result = np.empty(size,dtype=float if coordinate else complex)
    step = max(1,CHUNK//layout.dtype.itemsize)
    for i in range(0,size,step):
        check(cancel)
        count = min(size-i,step)
        raw = source.read(count*layout.dtype.itemsize)
        if len(raw)!=count*layout.dtype.itemsize:
            raise ValueError("Truncated material grid array")
        view = result[i:i+count]
        view[:] = np.frombuffer(raw,dtype=layout.dtype)
        if not np.isfinite(view).all():
            raise ValueError("Use finite numeric data for the material grid")
    return result.reshape(layout.shape,order='F' if layout.fortran else 'C')


class GridInput:
    """A lazily decoded field shared by the laws of one solve call."""
    def __init__(self,root,name,key,cancel):
        self.name = str(Path(name))
        self.path = Path(root)/self.name
        self.key = key
        self.cancel = cancel
        self.interpolate = None
        self.layouts = {}
        self._read(False)
        dims = tuple(self.layouts[a].size for a in AXES)
        if self.layouts[key].shape not in (dims,dims+(3,3)):
            raise ValueError(f"Grid for {key} needs one scalar or 3 by 3 matrix at each point")
        self.resident = 8*sum(dims)+16*self.layouts[key].size
        self.workspace = 4*CHUNK+16*max(dims)

    def __fspath__(self):
        return self.name

    def _read(self,decode):
        out = []
        try:
            with zipfile.ZipFile(self.path,'r') as archive:
                files = archive.namelist()
                for label in (*AXES,self.key):
                    check(self.cancel)
                    name = label+'.npy'
                    if files.count(name)!=1:
                        raise ValueError(f"Material grid needs exactly one array named {label}")
                    item = archive.getinfo(name)
                    with archive.open(item) as src:
                        coordinate = label in AXES
                        layout = _layout(src,item,coordinate)
                        if not decode:
                            self.layouts[label] = layout
                        else:
                            if layout!=self.layouts[label]:
                                raise ValueError("Material grid changed after preflight")
                            out.append(_stream(src,layout,coordinate,self.cancel))
        except ERRORS as exc:
            raise ValueError(f"Unreadable material grid {self.path.name}. Supply a NumPy NPZ file") from exc
        return out

    def evaluator(self):
        if self.interpolate is None:
            from .spatial import _interpolator
            x,y,z,values = self._read(True)
            self.interpolate = _interpolator((x,y,z),values,[0,1,2],self.key)
            self.axes = x,y,z
            self.values = values
        return self.interpolate

    def uniform_scalar(self):
        """Check every scalar or every tensor entry, including outside the skin."""
        self.evaluator()
        if not hasattr(self,'scalar'):
            a = self.values
            value = complex(a.flat[0])
            if not np.isfinite(value):
                raise ValueError(f"Nonfinite volume material in {self.key}")
            expected = value if a.ndim==3 else value*np.eye(3)
            for x,y in np.nditer((a,expected),flags=['external_loop','buffered'],buffersize=16384):
                check(self.cancel)
                if np.any(x!=y):
                    value = None
                    break
            self.scalar = value
        return self.scalar

    def norm_bound(self,bounds):
        """Bound a trilinear medium by the norms of all supporting knots.

        Include the bracketing knots at both ends of each axis. This
        covers interpolation between knots even for a very small body.
        """
        self.evaluator()
        if not hasattr(self,'volume_axis'):
            from .subcell import classify
            self.volume_axis = classify(self.values,self.key,self.cancel)
        intervals = []
        for x,lo,hi in zip(self.axes,*bounds):
            tol = 64*np.finfo(float).eps*max(1.,abs(x[0]),abs(x[-1]))
            if hi<x[0]-tol or lo>x[-1]+tol:
                raise ValueError(f"Spatial {self.key} grid does not overlap the material in meters")
            first = max(0,int(x.searchsorted(lo,side='right'))-1)
            end = min(len(x),int(x.searchsorted(hi))+1)
            intervals.append((first,end))
        if not hasattr(self,'bounds'):
            self.bounds = {}
        key = tuple(intervals)
        if key not in self.bounds:
            data = self.values[tuple(slice(a,b) for a,b in intervals)]
            dims = data.shape[:3]
            n = prod(dims)
            maximum = 0.
            for i in range(0,n,4096):
                check(self.cancel)
                block = data[np.unravel_index(np.arange(i,min(n,i+4096)),dims)]
                norms = abs(block) if block.ndim==1 else np.linalg.norm(block,2,axis=(1,2))
                maximum = max(maximum,float(norms.max()))
            self.bounds[key] = maximum
        return self.bounds[key]


def prepare_grids(blocks,materials,root,cancel):
    """Register each field once. Keep the caller's JSON and array inputs intact."""
    known = {}
    def register(specs,names):
        if not isinstance(specs,dict):
            return specs
        result = dict(specs)
        for name,record in specs.items():
            if not isinstance(record,dict):
                continue
            for key in names:
                v = record.get(key)
                if not isinstance(v,dict) or set(v)!={'grid'}:
                    continue
                path = v['grid']
                identity = str(Path(path)),key
                if identity not in known:
                    known[identity] = GridInput(root,path,key,cancel)
                if record is result[name]:
                    result[name] = dict(record)
                result[name][key] = dict(grid=known[identity])
        return result
    b = register(blocks,('sheet','impedance'))
    m = register(materials,('eps','mu'))
    cost = sum(g.resident for g in known.values())+max((g.workspace for g in known.values()),default=0)
    return b,m,cost
