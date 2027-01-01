"""World-coordinate fields shared by surface and volume material laws."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from .materials import value,TableInput


def _sequence(data,n):
    return ((isinstance(data,(list,tuple)) or isinstance(data,np.ndarray) and data.ndim>0)
            and len(data)==n)


def _constant(spec):
    if isinstance(spec,dict) and set(spec)=={'diagonal'}:
        data = spec['diagonal']
        if not _sequence(data,3):
            raise ValueError("Use three principal values for a diagonal tensor")
        return np.diag([value(x) for x in data])
    if isinstance(spec,dict) and set(spec)=={'tensor'}:
        data = spec['tensor']
        if not _sequence(data,3) or not all(_sequence(row,3) for row in data):
            raise ValueError("Use three rows of three entries for a material tensor")
        return np.array([[value(x) for x in row] for row in data])
    if isinstance(spec,dict):
        raise ValueError("A spatial property needs diagonal, tensor, grid or axis, at_m and values")
    return value(spec)*np.eye(3)


def _coordinates(x):
    a = np.asarray(x)
    if (a.ndim!=1 or a.dtype.kind not in 'iuf' or
            isinstance(x,(tuple,list)) and any(isinstance(v,(bool,np.bool_)) for v in x)):
        raise ValueError("Supply real numeric property coordinates in meters")
    return np.asarray(a,float)


def _gradient(spec):
    if not isinstance(spec['axis'],str) or spec['axis'] not in ('x','y','z'):
        raise ValueError("Material gradient axis must be x, y or z")
    x = _coordinates(spec['at_m'])
    if len(x)<2 or not np.isfinite(x).all() or not np.all(np.diff(x)>0):
        raise ValueError("Specify at least two strictly increasing property coordinates in meters")
    values = spec['values']
    if not _sequence(values,len(x)):
        raise ValueError("Supply a material value for each gradient coordinate")
    return x,np.array([_constant(v) for v in values])


def support(t,labels,names,blocks,cancel):
    """Enclose the interfaces of each named medium in the original frame.

    The footprint of an automatic coating is not known until the offset
    geometry has been built. Leave such laws for the material solver.
    """
    from .topology import check
    if not isinstance(blocks,dict):
        return {}
    specs = [blocks.get(name,blocks.get('*')) for name in names]
    if any(not isinstance(b,dict) or 'layers' in b for b in specs):
        return {}
    lower = np.full((len(names),3),np.inf)
    upper = -lower
    for i in range(0,len(t),32768):
        check(cancel)
        sl = slice(i,i+32768)
        np.minimum.at(lower,labels[sl],t[sl].min(1))
        np.maximum.at(upper,labels[sl],t[sl].max(1))
    box = {}
    for i,(b,lo,hi) in enumerate(zip(specs,lower,upper)):
        if not i%4096:
            check(cancel)
        if lo[0]>hi[0] or b.get('minus')==b.get('plus'):
            continue
        for name in (b.get('minus'),b.get('plus')):
            if name in (None,'air','pec'):
                continue
            if name in box:
                a,c = box[name]
                box[name] = np.minimum(a,lo),np.maximum(c,hi)
            else:
                box[name] = lo,hi
    return box


def _covers(axis,lo,hi):
    tol = 64*np.finfo(float).eps*max(1.,abs(axis[0]),abs(axis[-1]))
    return lo>=axis[0]-tol and hi<=axis[-1]+tol


def homogeneous(media,*,bounds=None):
    """Return equivalent scalars only if *all* regions are exactly isotropic.

    For a bounded table require full coverage of its material box and
    equality at every knot. Never infer uniformity from sampled values.
    """
    result = {}
    converted = []
    for name,spec in media.items():
        if not isinstance(spec,dict) or not spec:
            return media,[]
        if set(spec)=={'table'}:
            result[name] = spec
            continue
        if set(spec)-{'eps','mu'}:
            return media,[]
        region = result[name] = dict(spec)
        for key,law in spec.items():
            if callable(law):
                return media,[]
            if not isinstance(law,dict):
                continue
            if set(law)=={'axis','at_m','values'}:
                x,data = _gradient(law)
                tensor = data[0]
                if not np.all(data==tensor) or not bounds or name not in bounds:
                    return media,[]
                j = 'xyz'.index(law['axis'])
                lo,hi = bounds[name]
                if not _covers(x,lo[j],hi[j]):
                    return media,[]
            elif set(law)=={'grid'}:
                from .grid_data import GridInput
                grid = law['grid']
                if not isinstance(grid,GridInput) or not bounds or name not in bounds:
                    return media,[]
                scalar = grid.uniform_scalar()
                if scalar is None:
                    return media,[]
                lo,hi = bounds[name]
                if not all(_covers(x,a,b) for x,a,b in zip(grid.axes,lo,hi)):
                    return media,[]
                tensor = np.eye(3)*scalar
            elif set(law) in ({'diagonal'},{'tensor'}):
                tensor = _constant(law)
            else:
                return media,[]
            value = tensor[0,0]
            if not np.array_equal(tensor,np.eye(3)*value):
                return media,[]
            region[key] = complex(value)
            converted.append(f"{name}.{key}")
    return result,converted


def medium_key(spec):
    """An exact channel-by-channel comparison, including implicit vacuum properties.

    An equal internal cut otherwise affects which interface supplies a
    volume cell's normal. Do not infer equality from a few sample points.
    Different grid paths or different callable objects remain distinct.
    """
    if not isinstance(spec,dict) or not spec:
        raise ValueError("Specify volume properties in a dictionary")
    if set(spec)=={'table'}:
        tab = spec['table']
        return ('table',tab.name if isinstance(tab,TableInput) else str(Path(tab)))
    if set(spec)-{'eps','mu'}:
        raise ValueError("Volume properties must use eps, mu, or a bulk table")

    def law(v):
        if callable(v):
            return ('callable',id(v))
        if isinstance(v,dict):
            if set(v)=={'grid'}:
                return ('grid',str(Path(v['grid'])))
            if set(v)=={'axis','at_m','values'}:
                x,y = _gradient(v)
                return ('gradient',v['axis'],tuple(x),tuple(y.ravel()))
        return ('constant',tuple(_constant(v).ravel()))

    return tuple(law(spec.get(key,1.)) for key in ('eps','mu'))


def _interpolator(axes,values,indices,key):
    if any(x.ndim!=1 or not len(x) or not np.isfinite(x).all() or
           not np.all(np.diff(x)>0) for x in axes):
        raise ValueError("Specify strictly increasing property coordinates in meters")
    if values.shape not in (tuple(map(len,axes)),tuple(map(len,axes))+(3,3)):
        raise ValueError(f"Grid for {key} needs one scalar or 3 by 3 matrix at each point")
    fn = RegularGridInterpolator(axes,values)
    lower = np.array([x[0] for x in axes])
    upper = np.array([x[-1] for x in axes])
    epsilon = 64*np.finfo(float).eps*np.maximum(1.,np.maximum(abs(lower),abs(upper)))
    def interpolate(points):
        p = points[:,indices]
        if np.any((p<lower-epsilon)|(p>upper+epsilon)):
            raise ValueError(f"Spatial {key} grid must cover all sampled points in meters")
        return fn(np.clip(p,lower,upper))
    return interpolate


def sampler(spec,ghz,root,key):
    """Load once per law per frequency, return an (n,3,3) tensor evaluator."""
    if callable(spec):
        def evaluate(p):
            return spec(p.copy(),float(ghz))
    elif isinstance(spec,dict) and set(spec)=={'axis','at_m','values'}:
        x,data = _gradient(spec)
        evaluate = _interpolator((x,),data,['xyz'.index(spec['axis'])],key)
    elif isinstance(spec,dict) and set(spec)=={'grid'}:
        from .grid_data import GridInput
        ref = spec['grid']
        grid = ref if isinstance(ref,GridInput) else GridInput(root,ref,key,None)
        evaluate = grid.evaluator()
    else:
        a = _constant(spec)
        def evaluate(p):
            return a

    def sample(points):
        b = np.asarray(evaluate(points),complex)
        if b.shape==(len(points),):
            b = b[:,None,None]*np.eye(3)
        if b.shape==():
            b = b*np.eye(3)
        if b.shape==(3,3):
            b = np.broadcast_to(b,(len(points),3,3))
        if b.shape!=(len(points),3,3) or not np.isfinite(b).all():
            raise ValueError(f"Supply a finite scalar or 3 by 3 tensor for {key} per sample")
        if not np.allclose(b,b.transpose(0,2,1),atol=1.e-12,rtol=1.e-12):
            raise ValueError(f"Only reciprocal symmetric tensors are supported for {key}")
        return b
    return sample
