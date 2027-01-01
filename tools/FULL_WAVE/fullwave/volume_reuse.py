"""Reuse clipped domains locally in direct volume sweeps."""
from __future__ import annotations

from copy import deepcopy
import math

from .spatial import medium_key
from .topology import check


MAX_BYTES = 256*1024**2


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
        fields = ('cell_fractions','static_mean')
        data = {k:deepcopy(info[k]) for k in fields if k in info}
        lost = info['volume_resolution'].get('ambiguous_normals')
        a,b = self.counts
        self.entries[key(info)] = value,data,lost,info['alerts'][a:],info['notes'][b:]
