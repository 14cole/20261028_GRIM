"""Exclude enclosed volume polarizations behind closed perfect sheets.

The input has already passed the regional intersection and host checks.
Apply this reduction only for a perfect short at every requested frequency.
"""
from __future__ import annotations

import numpy as np

from .materials import impedance
from .topology import Mesh,check,index,orient,winding


def reduce_closed(mesh,specs,frequencies,root,cancel):
    def short(s):
        z = s.get('sheet')
        if z is None or isinstance(z,dict) or callable(z):
            return False
        return all(impedance(z,ghz,root)==0 for ghz in frequencies)
    perfect = np.array([short(s) for s in specs])[mesh.block]
    if not perfect.any():
        return None
    work = Mesh(mesh.points,mesh.faces.copy(),mesh.block.copy())
    part,closed = orient(work,allow_open=True,junctions=True)
    closed[part[~perfect]] = False
    if not closed.any():
        return None
    # Every point on a connected surface patch lies on one side of a
    # disjoint closed component. Break patches at all contact lines.
    _,first = np.unique(part,return_index=True)
    samples = mesh.triangles[first].mean(1)
    hide = np.zeros_like(closed)
    t = work.triangles
    for shell in np.flatnonzero(closed):
        check(cancel)
        wall = part==shell
        if np.intersect1d(mesh.faces[wall],mesh.faces[~wall]).size:
            raise ValueError("A closed PEC sheet touches another surface at isolated vertices")
        ids = np.flatnonzero((np.arange(len(first))!=shell)&~hide)
        if not len(ids):
            continue
        skin = t[wall]
        if len(skin)*len(ids)>100_000_000:
            raise ValueError("Too many unrelated patches to check inside the closed PEC sheet")
        for i in range(0,len(ids),max(1,250000//len(skin))):
            check(cancel)
            sl = ids[i:i+max(1,250000//len(skin))]
            count = winding(skin,samples[sl])
            if not np.all((abs(count)<.01)|(abs(count-1.)<.01)):
                raise ValueError("Ambiguous interior of a closed PEC sheet")
            hide[sl] |= count>.5
    # The regional ordering is from minus toward plus. The open sheet
    # orientation can be arbitrary because the hosts on both sides match.
    selected = ~hide[part]
    convert = selected&closed[part]
    forward = (mesh.faces==work.faces).all(axis=1)
    out = list(specs)
    blocks = mesh.block.copy()
    for same,name in [(True,'plus'),(False,'minus')]:
        mask = convert&(forward==same)
        for block in np.unique(mesh.block[mask]):
            blocks[mask&(mesh.block==block)] = len(out)
            out.append(dict(minus='pec',plus=specs[block][name]))
    used,labels = np.unique(blocks[selected],return_inverse=True)
    out = [out[i] for i in used]
    new = index(t[selected],labels.ravel(),weld=0.)
    new.notes = list(mesh.notes)
    new.notes.append(f"Treated {int((closed&~hide).sum())} closed zero-ohm sheets as PEC "
                     f"and removed {int(hide.sum())} enclosed surface patches")
    return new,out
