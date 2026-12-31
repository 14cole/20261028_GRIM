"""World-coordinate fields shared by surface and volume material laws."""
from __future__ import annotations

from pathlib import Path

import numpy as np
from scipy.interpolate import RegularGridInterpolator

from .materials import value


def _constant(spec):
    if isinstance(spec,dict) and set(spec)=={'diagonal'}:
        data = spec['diagonal']
        if not isinstance(data,(list,tuple,np.ndarray)) or len(data)!=3:
            raise ValueError("Use three principal values for a diagonal tensor")
        return np.diag([value(x) for x in data])
    if isinstance(spec,dict) and set(spec)=={'tensor'}:
        data = spec['tensor']
        if not isinstance(data,(list,tuple,np.ndarray)) or len(data)!=3 or any(
                not isinstance(row,(list,tuple,np.ndarray)) or len(row)!=3 for row in data):
            raise ValueError("Use three rows of three entries for a material tensor")
        return np.array([[value(x) for x in row] for row in data])
    if isinstance(spec,dict):
        raise ValueError("A spatial property needs diagonal, tensor, grid or axis, at_m and values")
    return value(spec)*np.eye(3)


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
        if spec['axis'] not in ('x','y','z'):
            raise ValueError("Material gradient axis must be x, y or z")
        x = np.asarray(spec['at_m'],float)
        if x.ndim!=1 or len(x)<2:
            raise ValueError("Specify at least two property coordinates in meters")
        data = np.array([_constant(v) for v in spec['values']])
        evaluate = _interpolator((x,),data,['xyz'.index(spec['axis'])],key)
    elif isinstance(spec,dict) and set(spec)=={'grid'}:
        try:
            with np.load(Path(root)/spec['grid'],allow_pickle=False) as grid:
                axes = tuple(np.asarray(grid[name],float) for name in ('x_m','y_m','z_m'))
                evaluate = _interpolator(axes,np.asarray(grid[key],complex),[0,1,2],key)
        except (KeyError,TypeError) as exc:
            raise ValueError(f"Expected an NPZ grid with x_m, y_m, z_m and {key}") from exc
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
