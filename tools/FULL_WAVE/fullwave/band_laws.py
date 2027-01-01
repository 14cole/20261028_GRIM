"""Conservative windows for optional frequency interpolation with scalar materials.

Read each CSV once before deciding what can be skipped. Bound variation by
splitting at every interior knot. These limits are additional to independent
checks on the computed fields, not error estimates for a new geometry.
"""
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

import numpy as np

from .boundary import wave_factor
from .materials import ETA0,bulk,impedance,read_table
from .topology import check
from .trace_law import spatial
from .transparent import THRESHOLD


@dataclass
class Windows:
    index: float
    loss: float
    fraction: float
    knots: np.ndarray
    reason: str | None
    tables: dict

    @property
    def active(self):
        return self.reason is None

    def describe(self):
        info = dict(index_bound=self.index,loss_scale=self.loss,
                    max_fraction=self.fraction,internal_knots=len(self.knots))
        if not self.active:
            info['direct_reason'] = self.reason
        return info

    def at(self,ghz,blocks,materials):
        """Use exactly the tables inspected during planning, including at a knot."""
        props = dict(materials or {})
        specs = {k:dict(s) for k,s in blocks.items()} if blocks is not None else None
        for (key,name),table in self.tables.items():
            sample = table.at(ghz)
            if key=='bulk':
                props[name] = dict(eps=sample[0],mu=sample[1])
            else:
                specs[name][key] = sample[0]
        return specs,props


def inspect(f,blocks,materials,root,cancel=None):
    """Characterize only simple lossy media and scalar sheets or skins in air.

    Interpolate only passive bulk materials with positive real parts.
    Disable material interpolation for the entire sweep
    on a possible topology or transparent-reference transition. Tables are
    interpolated linearly, so the endpoints bound the real components on
    each segment. Evaluate the actual requested samples for discrete tests.
    """
    blocks = {} if blocks is None else blocks
    if not isinstance(blocks,dict) or spatial(blocks.values()):
        raise ValueError("Band meshes need closed PEC or scalar homogeneous materials. "
                         "Use direct frequencies for a spatial surface law")
    if not materials and all(set(b)=={'minus','plus'} and b['minus']=='pec' and b['plus']=='air'
                             for b in blocks.values()):
        return None
    lo,hi = f.min(),f.max()
    tables,knots = {},set()
    index,loss,slope = 1.,1.,0.
    cause = None
    # Limit large changes in the material parameters even inside a
    # linear segment. The unit of a tabulated frequency is Hz here.
    def table(key,name,path):
        nonlocal slope,cause
        if not isinstance(path,(str,Path)):
            raise ValueError("Use a file name for a material table")
        t = tables[key,name] = read_table(Path(root)/path)
        if (key=='bulk')!=(t.kind=='bulk'):
            raise ValueError(f"Wrong material table type for {name}")
        first,last = t.at(lo),t.at(hi)
        hz = t.hz/1.e9
        inside = (hz>lo)&(hz<hi)
        knots.update(hz[inside].tolist())
        x = np.r_[lo,hz[inside],hi]
        values = []
        for a,body,b in zip(first,t.data,last):
            check(cancel)
            y = np.r_[a,body[inside],b]
            if key=='bulk' and np.any(y.real<=0.):
                cause = "A bulk table crosses a sign change. Check each frequency directly"
            if hi>lo:
                # Use the real part as a lower bound on magnitude.
                denom = np.minimum(y[:-1].real,y[1:].real)
                changing = (y[1:]!=y[:-1]) & (denom>0.)
                if changing.any():
                    rate = np.abs(np.diff(y)[changing])/denom[changing]
                    slope = max(slope,float(np.max(rate*x[1:][changing]/np.diff(x)[changing])))
            values.append(np.interp(f*1.e9,t.hz,body))
        return values

    media = []
    for name,spec in (materials or {}).items():
        check(cancel)
        if isinstance(spec,dict) and set(spec)=={'table'}:
            e,m = table('bulk',name,spec['table'])
        else:
            e,m = map(np.asarray,bulk(spec,lo,root))
        signed = np.any(e.real<=0.) or np.any(m.real<=0.)
        if signed:
            from .materials import require_damping
            require_damping(e,m)
            cause = "Sign-changing media require direct frequencies and separate surface-wave checks"
        if np.any(abs(e-1.)+abs(m-1.)<=THRESHOLD):
            cause = "A material approaches air. Keep all frequencies for the transparent reference"
        if any(np.any((e==other_e)&(m==other_m)) for other_e,other_m in media):
            cause = "Material regions coincide. The interface layout can change"
        media.append((e,m))
        index = max(index,float(np.sqrt(abs(e*m)).max()))
        if not signed:
            loss = min(loss,float(np.min(-e.imag/e.real-m.imag/m.real)))
    if index>3.:
        cause = "High bulk index. Check the interior wavelength at every frequency"
    for name,spec in blocks.items():
        check(cancel)
        for key in ('sheet','impedance'):
            if key not in spec:
                continue
            law = spec[key]
            if isinstance(law,str):
                z = table(key,name,law)[0]/ETA0
            else:
                z = np.asarray(impedance(law,lo,root)/ETA0)
            if (np.any(abs(z)>1.e4) or np.any((abs(z)>0.)&(abs(z)<1.e-6))):
                raise ValueError("Extreme impedance. Use an explicit PEC or a resolved material region")
            if materials:
                cause = "A sheet or opaque impedance is combined with material regions"
            else:
                index = max(index,wave_factor(np.atleast_1d(z),key=='sheet'))
            if np.any(z.real<=0.) or np.any(abs(z.imag)>z.real):
                cause = "A surface has low resistance or strong reactance"
            if np.any(abs(z-1.)<.03) and key=='impedance':
                cause = "An impedance approaches a match to air"
            loss = min(loss,float(np.min(2.*z.real/(1.+abs(z)**2))))
    if not np.isfinite([index,loss,slope]).all():
        raise ValueError("Nonfinite material scale for band planning")
    if loss<=0.:
        cause = "A lossless material can have narrow resonances"
    # At most 20% frequency span and 10% variation of any tabular
    # quantity relative to its smaller endpoint real part.
    fraction = min(.2,4.*loss,.1/slope if slope else 1.)
    if fraction<=1.e-6 and loss>0.:
        cause = "A material has very small loss or rapid dispersion"
    # Multiplication by scalars inside _preflight can round differently
    # from NumPy array operations here. Keep the common target identical.
    if index>1.:
        index *= 1.+16*np.finfo(float).eps
    return Windows(float(index),loss,max(0.,fraction),np.array(sorted(knots)),cause,tables)
