"""Fixed geometry and paired grids for the final full-scale tests."""
from __future__ import annotations

import numpy as np

from fullwave.native import project
from fullwave.symmetry import Symmetry,detect,replicate,sector
from fullwave.topology import edge_index,index,norm,orient as close,signed_volume

from .vehicles import AZ,EL,WORK,drawing,orient,skin


def projection_gap(a,b):
    """Sample CAD vertices, edge midpoints and centroids in both directions."""
    def gap(x,y):
        probes = np.vstack((x.reshape(-1,3),x.mean(1),
                            ((x+np.roll(x,1,axis=1))/2.).reshape(-1,3)))
        return float(norm(project(y,probes)[0]-probes).max())
    return max(gap(a,b),gap(b,a))


def missing_fin():
    """Remove the +x aft fin in the original CAD frame. Keep the +y half."""
    t = drawing('canards')
    barrel = .0762
    aft = t[:,:,2].max(1)<.6
    far = norm(t[:,:,:2]).max(1)>barrel+.0001
    remove = aft&far&(t[:,:,0].mean(1)>.05)
    if remove.sum()!=20:
        raise ValueError('Aft fin face selection changed')
    open_mesh = index(t[~remove])
    edge,_,offsets = edge_index(open_mesh.faces)
    gap = open_mesh.points[edge[np.diff(offsets)==1]]
    if len(gap)!=10 or not np.all(gap[:,:,0]>.0759):
        raise ValueError('Unexpected fin root')
    # The cut lies on two flats of the regular polygonal barrel.
    # Meet the axis of the ridge at the same station as each exposed
    # vertex. Drop a degenerate triangle at either end of the root.
    patch = []
    for a,b in gap:
        c,d = np.array([barrel,0.,b[2]]),np.array([barrel,0.,a[2]])
        for tri in ([a,b,c],[a,c,d]):
            x,y,z = tri
            if np.linalg.norm(np.cross(y-x,z-x))>1.e-14:
                patch.append(tri)
    repaired = index(np.concatenate((open_mesh.triangles,patch)))
    # The two sides of the ridge have different knot sequences.
    # Mirror just the retained half, including its patch.
    sym = Symmetry(np.zeros(3),(1,))
    positive = sector(repaired,sym)
    full = replicate(positive,sym,1.e-10)
    _,closed = close(full)
    if not np.array_equal(closed,[True]):
        raise ValueError('Expected one closed skin after removing the fin')
    found = detect(full)
    if found.axes!=(1,) or found.order!=2:
        raise ValueError('Expected one longitudinal mirror')
    return full.triangles


def geometry_summary():
    t = drawing('canards')
    modified = missing_fin()
    sym = Symmetry(np.zeros(3),(1,))
    intact = replicate(sector(index(t),sym),sym,1.e-10)
    close(intact)
    return dict(original_faces=len(t),new_faces=len(modified),
                size_m=np.ptp(modified,axis=(0,1)).tolist(),
                before_volume_m3=float(signed_volume(intact.triangles)),
                after_volume_m3=float(signed_volume(modified)),
                missing_volume_m3=float(signed_volume(intact.triangles)-signed_volume(modified)),
                mirror_gap_m=projection_gap(t,intact.triangles),
                mirrors=list(detect(index(modified)).axes))


GRIDS = dict(A=.24,B=.208)
CUTS = {f'seven-{mode}-{g}-{grid}':(mode,g,grid)
        for mode in ('pec','all') for g in (3,6,10) for grid in GRIDS}
LAYERS = {f'layer-3-{grid}':grid for grid in GRIDS}


def dielectric():
    from .baseline import fixture
    t,_,_,_ = fixture('rocket',3.)
    material = dict(eps=[2.72,-.08],mu=1.)
    film = dict(thickness_m=.002,material='dielectric')
    return t,dict(blocks={'*':dict(minus='pec',plus='air',layers=[film])},
                  materials={'dielectric':material})


def experiment(tag):
    options = dict(quality='survey',threads=4,scratch_dir=str(WORK),pack_scratch=True,
                   leaf_size=1280,rank_tolerance=3.e-5,scratch_gb=27.,
                   algorithm='symmetric',projection_looks=181)
    if tag in LAYERS:
        t,spec = dielectric()
        options.update(bevel_ratio=3.,spacing=GRIDS[LAYERS[tag]],leaf_size=2048)
        return t,spec,options,3.,AZ,EL
    mode,g,grid = CUTS[tag]
    mesh,spec = skin(orient(missing_fin()),mode)
    options.update(align=False,spacing=GRIDS[grid])
    if mode=='pec':
        options.pop('projection_looks')
        options.update(algorithm='axial',share=.01)
    return mesh,spec,options,float(g),AZ,EL
