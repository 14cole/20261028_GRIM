"""Reuse clipped domains locally in direct volume sweeps."""
from __future__ import annotations

from collections import deque
from copy import deepcopy
import math

import numpy as np

from .spatial import medium_key
from .topology import check


MAX_BYTES = 256*1024**2
MAX_STEP = .25
MAX_GAIN = 32.


def fixed(media):
    """A table or spatial property must still be sampled on every grid."""
    return all('table' not in law and not any(
        callable(v) or isinstance(v,dict) and ('grid' in v or 'axis' in v)
        for v in law.values()) for law in media.values())


def key(item):
    return (tuple(item['shape']),item['cell_m'],item['volume_resolution']['interface_normal'],
            item.get('static_mean',{}).get('enabled',False))


class Cells:
    """One immutable geometry and its coarse and fine grids, never across jobs."""
    def __init__(self):
        self.entries = {}
        self.properties = None

    def plan(self,media,records,budget):
        complete = fixed(media)
        stamp = tuple(medium_key(spec) for spec in media.values()) if complete else None
        if self.properties!=stamp:
            self.entries.clear()
        self.properties = stamp
        # A purely electric slice can keep its full six-component parent.
        # Geometry only retains indices and fractions for each material,
        # plus normals, points, active and flat indices, never the skin.
        n = sum(math.prod(item['shape']) for item in records)
        reserve = n*(384 if complete else 112+24*len(media))
        reserve += (8192+2048*len(media))*len(records)
        space = min(MAX_BYTES,budget//12,budget-max(r['estimated_bytes'] for r in records))
        if (reserve>space or not complete and any('static_mean' in r for r in records)):
            # Table-driven static corrections can change between frequencies.
            self.entries.clear()
            return
        self.entries = {key(r):self.entries[key(r)] for r in records if key(r) in self.entries}
        for r in records:
            r['estimated_bytes'] += reserve
            r['volume_reuse'] = dict(mode='contrast' if complete else 'geometry',
                                     reserved_bytes=reserve)

    def get(self,info,cancel):
        check(cancel)
        h = self.entries.get(key(info))
        state = info['volume_reuse']
        state['reused'] = h is not None
        if h is None:
            self.counts = len(info['alerts']),len(info['notes'])
            return
        value,metadata,lost,alerts,notes = h
        info.update(deepcopy(metadata))
        if lost is not None:
            info['volume_resolution']['ambiguous_normals'] = lost
        if 'static_mean' in metadata and metadata['static_mean'].get('enabled'):
            info['static_mean'].update(reused=True,surface_seconds=0.,grid_seconds=0.)
        info['alerts'].extend(alerts)
        info['notes'].extend(notes)
        return value

    def put(self,info,value):
        # Copy diagnostic subtrees before a later residual or polarization
        # check can add frequency-dependent results to them.
        fields = ('cell_fractions','static_mean','interface_projection')
        data = {k:deepcopy(info[k]) for k in fields if k in info}
        lost = info['volume_resolution'].get('ambiguous_normals')
        a,b = self.counts
        self.entries[key(info)] = value,data,lost,info['alerts'][a:],info['notes'][b:]


def weights(history,k):
    """Trim older nodes if extrapolation would amplify solved errors too much."""
    prior = [v[0] for v in history]
    for i in range(len(prior)):
        x = np.asarray(prior[i:])
        delta = x[:,None]-x[None,:]
        np.fill_diagonal(delta,1.)
        with np.errstate(over='ignore',divide='ignore',invalid='ignore'):
            f = (k-x[None,:])/delta
            np.fill_diagonal(f,1.)
            w = np.prod(f,axis=1)
        if np.isfinite(w).all() and abs(w).sum()<=MAX_GAIN:
            return w
    return np.empty(0)


class Starts:
    """Direct solves only. Never translate a polarization onto a different grid."""
    def __init__(self,freq,columns):
        self.length = min(5,len(freq)-1)
        self.requested = self.columns = columns
        self.grids = {}
        self.limit = None

    def plan(self,records,budget):
        if any(r['volume_iteration']['first']!='gmres' for r in records):
            self.grids.clear()
            return
        # Budget both polarizations of every expected direction before
        # symmetry. For angular cuts this includes training and checks.
        # A null or fallback may fill a free slot but cannot grow the cache.
        width = max(2*r['angular_plan']['estimated_looks'] if 'angular_plan' in r
                    else self.requested for r in records)
        if width!=self.columns:
            self.columns = width
            self.grids.clear()
        # Include transient prediction and phase work in both estimates.
        n = sum(math.prod(r['shape']) for r in records)
        space = min(MAX_BYTES,budget//12,budget-max(r['estimated_bytes'] for r in records))
        for count in range(self.length,1,-1):
            reserve = 96*n*(self.columns*count+4)+len(records)*self.columns*4096
            if reserve<=space:
                break
        else:
            self.grids.clear()
            return
        if count!=self.limit:
            self.grids.clear()
            self.limit = count
        self.grids = {key(r):self.grids.get(key(r),{}) for r in records}
        for r in records:
            r['estimated_bytes'] += reserve
            r['volume_prediction'] = dict(history_limit=count,reserved_bytes=reserve,
                column_limit=self.columns,
                columns=0,predicted=0,maximum_gain=0.,max_history=0,wide_steps=0,
                rejected=0,cold_retries=0)

    def column(self,info,k,direction,polarization,components):
        row = info['volume_prediction']
        row['columns'] += 1
        grid = self.grids[key(info)]
        tag = (*direction,*polarization)
        if tag not in grid and len(grid)>=self.columns:
            return
        count = row['history_limit']
        if tag not in grid or grid[tag].maxlen!=count:
            grid[tag] = deque(maxlen=count)
        history = grid[tag]
        if history:
            previous,u = history[-1]
            # A requested ray can coincide with an angular training ray.
            # Solve the check cold and do not insert a duplicate abscissa.
            if k==previous:
                return
            # Changes to the active component count or very wide steps
            # need a fresh start. Keep even the most recent extrapolation
            # local to the incident phase scale.
            if u.shape!=components or abs(k-previous)*max(info['shape'])*info['cell_m']>MAX_STEP:
                row['wide_steps'] += 1
                history.clear()
        return history


def initial(history,k,carrier,norm,info):
    """Restore the current incident phase after predicting each cell amplitude."""
    if not history or norm==0.:
        return
    row = info['volume_prediction']
    w = weights(history,k)
    x = np.zeros_like(history[-1][1])
    for c,(_,y) in zip(w,list(history)[-len(w):]):
        x += c*y
    x *= carrier[:,None]
    size = np.linalg.norm(x)
    if not 0.<size<=4*norm:
        row['rejected'] += 1
        return
    row['predicted'] += 1
    row['maximum_gain'] = max(row['maximum_gain'],float(abs(w).sum()))
    row['max_history'] = max(row['max_history'],len(w))
    return x.ravel()
