"""Physical sheet jumps and impedance currents coupled to a volume grid.

Material interfaces are already represented by volume polarization. A
conductive film on such an interface contributes just its physical jump.
Keep the magnetic equivalent current on closed opaque surfaces only.
"""
from itertools import product
from types import SimpleNamespace

import numpy as np

from .boundary import orient_skin
from .native import project
from .remesh import fit_surface
from .symmetry import Symmetry,detect,symmetric_mesh
from .topology import check,contacts,norm,normals,orient,prepare_pec,prepare_sheets
from .trace_law import SurfaceLaws


def validate(laws,blocks):
    if (laws.hard and any('sheet' in s and s['minus']==s['plus']!='air'
                          for s in blocks)):
        raise ValueError("Strong reactance with an embedded sheet is unreliable on the volume grid. "
                         "Use homogeneous regions with the surface method if the material is uniform")


def check_contrast(law,index):
    if law['embedded_panels'] and index>2.:
        raise ValueError("An embedded sheet with high volume contrast can give inaccurate fields even "
                         "after residual convergence. Use homogeneous regions when they apply")


def build(mesh,specs,k,ghz,root,opts,cancel,cell):
    from .hybrid import Skin
    tags = [i for i,s in enumerate(specs) if 'sheet' in s or 'pec' in (s['minus'],s['plus'])]
    lut = np.full(len(specs),-1)
    lut[tags] = np.arange(len(tags))
    selected = lut[mesh.block]>=0
    labels,tri = lut[mesh.block[selected]],mesh.triangles[selected]
    blocks = [specs[i] for i in tags]
    sheet = np.array(['sheet' in s for s in blocks])
    if np.any(sheet):
        source = prepare_sheets(tri,labels,sheet,weld=opts.weld_m,cancel=cancel,join=False)
        orient_skin(source,sheet)
    else:
        source = prepare_pec(tri,labels,weld=opts.weld_m,cancel=cancel,join=False)
    if len(source.faces)!=len(tri):
        raise ValueError("Buried or crossing conductors in the volume model. Supply exposed interfaces")
    scene = SimpleNamespace(mesh=source,boundaries=blocks,kind='sheet',root=root)
    laws = SurfaceLaws(scene,ghz,cancel,dual_wall=opts.dual_wall)
    validate(laws,blocks)
    area = .5*norm(np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])).sum()
    spacing,grade,minimum = opts.settings()
    h = min(2*np.pi*spacing/(k*laws.planned_ratio),np.sqrt(3.45*area/minimum))
    order = 2
    if cell is not None and any({s['minus'],s['plus']}-{'air','pec'} for s in blocks):
        h = min(h,.5*np.sqrt(3.)*cell)
        order = max(2,int(np.ceil(cell/h)))
        if order>4:
            raise ValueError("Increase volume_cells for the fine conducting surface mesh")
    if 3.45*area/h**2>450000 or min(k*source.size,k*h)<.001:
        raise ValueError("Coupled conducting surface is too large or has electrically tiny edges")
    group = detect(source,cancel=cancel) if opts.symmetry else Symmetry(np.zeros(3))
    clear = None
    if opts.gap_refine and not sheet.all():
        from .proximity import discover
        clear = discover(source,(~sheet[source.block]).astype(np.int8),h,cancel,
                         sag=.01 if opts.quality=='fine' else .0225)
    m = symmetric_mesh(source,group,h,grading=grade,cancel=cancel,max_faces=300000,clearance=clear)
    if opts.fit:
        m = fit_surface(m,source,group,h,cancel,clear)
    orient(m,allow_open=sheet.any(),junctions=sheet.any())
    orient_skin(m,sheet)
    if len(contacts(m,cancel)):
        raise ValueError("Remeshed sheet or impedance skin intersects itself. Reduce the surface spacing")
    closed = ~sheet[m.block]
    sided = np.zeros(len(m.faces),np.int8)
    # Use the original regional normals to orient the volume-side
    # sampling on a film shared by material and air. The open sheet
    # mesher is free to reverse any independent patch.
    for block in np.flatnonzero(sheet):
        check(cancel)
        spec = blocks[block]
        keep = int(spec['minus']=='air')-int(spec['plus']=='air')
        if keep:
            ids = np.flatnonzero(m.block==block)
            original = tri[labels==block]
            new = m.triangles[ids]
            _,which = project(original,new.mean(1))
            dot = np.einsum('ij,ij->i',normals(new),normals(original)[which])
            if np.any(abs(dot)<.5):
                raise ValueError("Cannot identify the volume side of a film. Refine the interface")
            sided[ids] = keep*np.sign(dot)
    op,j,magnetic,_ = laws.exterior(m,Symmetry(np.zeros(3)),k,opts.quality=='fine')
    validate(laws,blocks)
    description = laws.describe()
    embedded = np.array(['sheet' in s and s['minus']==s['plus']!='air' for s in blocks])
    description.update(sheet_panels=int((~closed).sum()),skin_panels=int(closed.sum()),
                       one_sided_panels=int(np.count_nonzero(sided)),reactive=bool(laws.hard),
                       embedded_panels=int(embedded[m.block].sum()),
                       matched=bool(laws.matched))
    if not closed.all():
        order += order%2
    return Skin(m,j,h,k,order,magnetic,op,closed,sided[~closed],description)


def average(s,points,d,cancel):
    """Integrate across free sheets and on the bulk side of surface films.

    Return the same point/owner/weight list for reciprocal transfer,
    excitation, reception and fields at interior controls. Keep the far
    prefix intact. Within each near cell all samples are contiguous.
    """
    from .hybrid import _taps,_wall_distance
    t = s.mesh.triangles
    solid,sheet = t[s.closed],t[~s.closed]
    near = norm(points-project(sheet,points)[0])<.88*d
    far = np.flatnonzero(~near)
    if len(solid) and len(far):
        old,owners,w,cut,slivers = _taps(solid,points[far],d,s.order,cancel)
        before = old,far[owners],w
    else:
        before = points[far],far,np.ones(len(far))
        cut = slivers = 0
    if not np.any(near):
        return *before,cut,slivers
    # Even order avoids sampling the middle of an axis-aligned sheet.
    order = s.order+s.order%2
    grid,weight = np.polynomial.legendre.leggauss(order)
    product_idx = np.array(list(product(range(order),repeat=3)))
    delta = grid[product_idx]*(.5*d)
    quadrature = np.prod(weight[product_idx],axis=1)
    normal = normals(sheet)
    if len(solid):
        metal = normals(solid)
    ids = np.flatnonzero(near)
    result = [before]
    for start in range(0,len(ids),512):
        check(cancel)
        batch = ids[start:start+512]
        x = (points[batch,None]+delta).reshape(-1,3)
        for attempt in range(2):
            y,j = project(sheet,x)
            distance = norm(x-y)
            side = s.sided[j]
            v = np.einsum('ij,ij->i',x-y,normal[j])
            valid = (side==0)|(side*v>1.e-6*d)
            if len(solid):
                q,i = project(solid,x)
                valid &= _wall_distance(solid,x,q,i,metal,1.e-6*d,cancel)>1.e-6*d
            weights = valid.reshape(len(batch),-1)*quadrature
            total = weights.sum(axis=1)
            missing = total<=0.
            if not np.any(missing):
                break
            if attempt:
                raise ValueError("A volume sliver by a sheet has no usable sample. Refine the volume cells")
            # A cell with a small dielectric fill can miss every
            # Gauss node. Move the outer nodes just inside the cube
            # corners, retaining the original cell volume fraction.
            x.reshape(len(batch),-1,3)[missing] = (points[batch[missing],None]+
                                                    delta*(.998/grid.max()))
            slivers += int(missing.sum())
        weights = (weights/total[:,None]).ravel()
        owners = np.repeat(batch,len(delta))
        # A diagonal plane can pass through a Gauss point. Give equal
        # weight to the two traces there, away from a conducting seam.
        split = (distance<1.e-6*d)&valid
        if split.any():
            if len(solid) and np.any(norm(x[split]-q[split])<.001*d):
                raise ValueError("A volume sample falls on a conducting junction. Refine the volume cells")
            weights[split] *= .5
            take = np.repeat(np.flatnonzero(valid),1+split[valid].astype(int))
            offset = np.zeros((len(take),3))
            offset[split[take]] = (np.repeat(normal[j[split]],2,axis=0)*
                                   np.tile([-.0001*d,.0001*d],int(split.sum()))[:,None])
            samples = x[take]+offset
            changed = samples[split[take]]
            if np.any(norm(changed-project(sheet,changed)[0])<1.e-6*d):
                raise ValueError("A paired volume sample hits another sheet. Refine the volume cells")
        else:
            take = np.flatnonzero(valid)
            samples = x[take]
        result.append((samples,owners[take],weights[take]))
    xyz,owner,w = [np.concatenate(a) for a in zip(*result)]
    return xyz,owner,w,cut+len(ids),slivers
