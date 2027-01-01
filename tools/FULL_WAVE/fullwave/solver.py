"""Standalone sweep planning, preflight checks and field evaluation."""
from __future__ import annotations

from dataclasses import dataclass, replace
from functools import partial
import math
from numbers import Real
import os
from pathlib import Path
import sys
import shutil
from time import perf_counter

import numpy as np

from .assembly import Operator, waves
from . import regions
from .boundary import surface_system, boundary_values, wave_factor, mixed_surface, orient_skin, sheet_scale
from .direct import Stats, solve_blocks, row_plan, slab_rows
from .files import Result, axis, frame, read_surface_blocks
from .materials import C0, SCALES
from . import displacement
from .remesh import fit_surface
from .refinement import (COARSE_TARGET, THIN_WALL, compare as _compare,
                         compare_surfaces, surface_resolution, record_motion)
from .symmetry import Symmetry, detect, fold_looks, sectors, symmetric_mesh
from .topology import Mesh, check, contacts, norm, orient, prepare_pec, prepare_sheets
from .trace_law import spatial, SurfaceLaws


def _tell(message):
    print(message, file=sys.stderr, flush=True)


_PROFILES = {'survey': (.208, .8, 1000), 'standard': (.175, .65, 2600),
             'fine': (.115, .52, 4800)}


@dataclass(frozen=True)
class Options:
    quality: str = 'standard'
    spacing: float | None = None
    grading: float | None = None
    minimum: int | None = None
    threads: int = 4
    memory_gb: float = 24.
    scratch_dir: str | os.PathLike | None = None
    scratch_gb: float | None = None
    cache_waves: bool | None = None
    symmetry: bool = True
    align: bool = True
    angular_interpolation: bool = True
    frequency_tolerance: float | None = None
    band_mesh: bool | None = None
    share: float = .03
    compress_rhs: bool | None = None
    precision: str = 'auto'
    algorithm: str = 'auto'
    near_tolerance: float | None = None
    rank_tolerance: float = 1.e-5
    leaf_size: int = 1280
    fit: bool = True
    gap_refine: bool = True
    interior_points: int = 20
    chief_points: int = 0
    miter_limit: float = 5.
    verify: bool = False
    strict: bool = False
    weld_m: float | None = None
    volume_cells: int | None = None
    volume_extrapolate: bool | None = None
    pack_scratch: bool = False
    smooth_rings: bool = False
    fin_refine: bool | None = None
    power_check: str | None = None
    air_reference: bool | None = None
    compress_joins: bool = False
    mirror_rings: bool = False
    bevel_ratio: float | None = None
    factor_tolerance: float | None = None
    projection_looks: int | None = None
    defer_merges: bool = False
    correction_cache_gb: float | None = None
    tip_refine: bool = False
    geometry_tolerance: float | None = None
    prism_intervals: int | None = None
    ring_extrapolate: bool = False
    solid_order: tuple[str,...] | list[str] | None = None
    volume_iteration: str = 'auto'
    volume_prediction: bool = True
    volume_basis: bool = True
    dual_wall: bool = False
    volume_images: bool = True
    smooth_check: bool = False

    def settings(self):
        if not isinstance(self.volume_iteration,str) or self.volume_iteration not in ('auto','gmres','compact'):
            raise ValueError("volume_iteration must be auto, gmres or compact")
        if self.solid_order is not None:
            order = self.solid_order
            if (not isinstance(order,(tuple,list)) or len(order)<2 or
                    not all(isinstance(k,str) and k!='*' for k in order) or
                    len(set(order))!=len(order)):
                raise ValueError("solid_order must list distinct block names, lowest priority first")
        # Strings such as "false" are truthy in Python. Catch type mistakes
        # here, before a flag can change the geometry or the solution method.
        for name in ('symmetry','align','angular_interpolation','fit','gap_refine',
                     'verify','strict','pack_scratch','smooth_rings','compress_joins','mirror_rings','ring_extrapolate',
                     'defer_merges','tip_refine','volume_prediction','volume_basis','dual_wall','volume_images','smooth_check'):
            if type(getattr(self,name)) is not bool:
                raise ValueError(f"{name} must be true or false")
        for name in ('cache_waves','band_mesh','compress_rhs','volume_extrapolate','fin_refine','air_reference'):
            value = getattr(self,name)
            if value is not None and type(value) is not bool:
                raise ValueError(f"{name} must be true, false or null")
        for name in ('quality','algorithm','precision'):
            if not isinstance(getattr(self,name),str):
                raise ValueError(f"{name} must be a string")
        for name in ('threads','leaf_size','interior_points','chief_points','minimum','volume_cells'):
            value = getattr(self,name)
            if value is None and name in ('minimum','volume_cells'):
                continue
            if type(value) is not int:
                raise ValueError(f"{name} must be an integer")
        for name in ('memory_gb','miter_limit','share','rank_tolerance','scratch_gb',
                     'spacing','grading','frequency_tolerance','near_tolerance','weld_m','bevel_ratio','factor_tolerance',
                     'correction_cache_gb','geometry_tolerance'):
            value = getattr(self,name)
            if value is None and name not in ('memory_gb','miter_limit','share','rank_tolerance'):
                continue
            if isinstance(value,bool) or not isinstance(value,Real) or not math.isfinite(value):
                raise ValueError(f"{name} must be a finite real number")
        if self.scratch_dir is not None and not isinstance(self.scratch_dir,(str,os.PathLike)):
            raise ValueError("scratch_dir must be a path")
        if self.prism_intervals is not None:
            if type(self.prism_intervals) is not int or self.prism_intervals<1:
                raise ValueError("prism_intervals must be a positive integer per coating material")
            if (self.bevel_ratio is not None or self.volume_cells is not None or self.air_reference
                    or self.algorithm in ('cyclic','dihedral') or self.smooth_rings or self.mirror_rings):
                raise ValueError("prism_intervals needs a uniform metal-backed stack without bevels, "
                                 "volume cells, air subtraction or cyclic settings")
        if self.algorithm not in ('auto','dense','hierarchical','axial','symmetric','cyclic','dihedral','loop_tree'):
            raise ValueError("Algorithm must be auto, dense, hierarchical, axial, symmetric, cyclic, dihedral or loop_tree")
        if self.algorithm in ('cyclic','dihedral') and (
                not self.symmetry or self.scratch_dir is not None or self.precision=='mixed'):
            raise ValueError("Cyclic modes require symmetry and in-memory double precision")
        if self.projection_looks is not None:
            if (type(self.projection_looks) is not int or self.projection_looks<1
                    or self.algorithm!='symmetric' or self.scratch_dir is None or self.chief_points):
                raise ValueError("projection_looks requires a positive integer, algorithm=symmetric, "
                                 "scratch_dir and chief_points=0")
        if self.defer_merges and (self.scratch_dir is None or self.algorithm not in ('symmetric','axial')):
            raise ValueError("defer_merges requires scratch_dir and the axial or symmetric algorithm")
        if self.correction_cache_gb is not None and (not 0.<self.correction_cache_gb<=1024 or
                self.scratch_dir is None or self.factor_tolerance is None):
            raise ValueError("correction_cache_gb requires a positive size up to 1024 GB, "
                             "scratch_dir and factor_tolerance")
        if self.factor_tolerance is not None:
            if (self.algorithm not in ('hierarchical','axial','symmetric') or self.precision=='double'
                    or self.rank_tolerance<5.e-6 or self.compress_joins
                    or not 2.e-4<=self.factor_tolerance<=.03):
                raise ValueError("factor_tolerance requires a value from 0.0002 to 0.03, "
                                 "an explicit compressed algorithm, auto or mixed precision, "
                                 "rank_tolerance >= 5e-6 and compress_joins=false")
        if self.compress_joins and (self.algorithm!='symmetric' or self.precision=='double'
                                    or self.rank_tolerance<1.e-5):
            raise ValueError("compress_joins requires the symmetric algorithm, "
                             "auto or mixed precision and rank_tolerance >= 1e-5")
        if self.scratch_gb is not None and (self.scratch_dir is None or
                self.algorithm not in ('hierarchical','axial','symmetric') or
                not .001<=self.scratch_gb<1.e6):
            raise ValueError("A scratch cap in GB requires a compressed algorithm and scratch_dir")
        if self.pack_scratch and (
                self.algorithm not in ('hierarchical','axial','symmetric') or
                self.scratch_dir is None or self.precision=='double' or self.rank_tolerance<1.e-5):
            raise ValueError("pack_scratch requires scratch_dir, "
                             "a compressed algorithm, auto or mixed precision and rank_tolerance >= 1e-5")
        if self.power_check not in (None,'lossless','passive'):
            raise ValueError("Use power_check=passive or lossless, or leave it unset")
        if self.power_check and self.frequency_tolerance is not None:
            raise ValueError("Power checks require currents at every frequency. Omit frequency_tolerance")
        if self.geometry_tolerance is not None and self.geometry_tolerance<=0.:
            raise ValueError("geometry_tolerance must be positive in radians")
        if (self.tip_refine or self.geometry_tolerance is not None) and (
                self.algorithm=='cyclic' or self.smooth_rings or self.mirror_rings):
            name = 'tip_refine' if self.tip_refine else 'geometry_tolerance'
            raise ValueError(f"{name} uses ordinary triangle meshes. Remove the cyclic ring settings")
        if (self.smooth_rings or self.mirror_rings) and (
                self.algorithm not in ('auto','cyclic') or not self.symmetry or
                self.scratch_dir is not None or self.precision=='mixed' or self.volume_cells is not None):
            name = 'mirror_rings' if self.mirror_rings else 'smooth_rings'
            raise ValueError(f"{name} requires cyclic or automatic surface symmetry, in memory, "
                             "with double or automatic precision")
        if self.near_tolerance is not None and not 1.e-8<=self.near_tolerance<=1.e-2:
            raise ValueError("Choose a near-pair tolerance between 1e-8 and 1e-2")
        if self.frequency_tolerance is not None:
            if not 1.e-7<=self.frequency_tolerance<=.02:
                raise ValueError("Choose a relative frequency tolerance from 1e-7 to 0.02")
            if self.strict or self.verify or self.share==0. or self.volume_cells is not None:
                raise ValueError("Frequency interpolation requires share > 0 and surface equations "
                                 "without verify or strict")
        if not 1.e-8<=self.rank_tolerance<=1.e-4:
            raise ValueError("Relative rank tolerance must be between 1e-8 and 1e-4")
        if not 128<=self.leaf_size<=4096:
            raise ValueError("Use an integer hierarchical leaf size from 128 to 4096")
        if self.precision not in ('double','mixed','auto'):
            raise ValueError("Choose precision auto, double or mixed")
        if self.quality not in _PROFILES:
            raise ValueError("Quality must be survey, standard or fine")
        defaults = _PROFILES[self.quality]
        spacing, grading, minimum = [a if b is None else b for a, b in
                                     zip(defaults, (self.spacing, self.grading, self.minimum))]
        if not (.01<=spacing<=.24 and .15<=grading<=1. and 20<=minimum<=300000):
            raise ValueError("Check spacing in wavelengths, edge grading and minimum mesh size")
        if not (.05<=self.memory_gb<=1024 and 1<=self.threads<=64):
            raise ValueError("Check numeric memory budget in GB and integer thread count")
        if not 0<=self.interior_points<=64:
            raise ValueError("Use 0 to 64 interior check points")
        if not 0<=self.chief_points<=32:
            raise ValueError("Use 0 to 32 CHIEF points")
        if self.chief_points and (not self.interior_points or self.algorithm!='symmetric'):
            raise ValueError("CHIEF needs algorithm=symmetric and separate interior check points")
        if self.bevel_ratio is not None and not 2.<=self.bevel_ratio<=32.:
            raise ValueError("Choose a coating bevel ratio between 2 and 32")
        if not 1.<=self.miter_limit<=32.:
            raise ValueError("Use a coating miter limit from 1 to 32 layer thicknesses")
        if not 0<=self.share<=.5:
            raise ValueError("The magnetic share must be between zero and one half")
        return spacing, grading, minimum


@dataclass
class Scene:
    mesh: Mesh
    symmetry: Symmetry
    area: float
    names: tuple
    boundaries: list
    materials: dict
    root: Path
    kind: str = 'pec'
    profile: object = None
    coating: object = None


@dataclass
class Prepared:
    mesh: Mesh
    k: float
    spacing: float
    operator: Operator
    electric: object
    magnetic: object
    blocks: list
    symmetry: Symmetry
    diagnostics: dict
    alerts: list
    modes: object = None
    probe_count: int = 0
    probe_sign: object = None
    cut: object = None
    smooth: object = None


def _input(mesh,units,cancel=None,limit_bytes=None):
    loaded = isinstance(mesh,(str,os.PathLike))
    if loaded:
        t,b,names = read_surface_blocks(mesh,cancel=cancel,limit_bytes=limit_bytes)
    elif isinstance(mesh, tuple) and len(mesh)==3 and np.ndim(mesh[0])==3:
        t, b, names = mesh
        if isinstance(names,(str,bytes)):
            raise ValueError("Supply a sequence of surface block names")
        t, b, names = np.asarray(t), np.asarray(b), tuple(names)
    else:
        t = np.asarray(mesh)
        if t.ndim!=3:
            raise ValueError("Pass a surface file or an array of triangles")
        b, names = np.zeros(len(t), int), ('',)
    if t.ndim!=3 or t.shape[1:]!=(3,3) or not len(t) or t.dtype.kind not in 'iuf':
        raise ValueError("Expected a nonempty real array of triangles with shape (N,3,3)")
    if b.shape!=(len(t),) or b.dtype.kind not in 'iu':
        raise ValueError("Supply one integer surface block index per triangle")
    if (not names or not all(isinstance(n,str) for n in names) or len(set(names))!=len(names)
            or b.min()<0 or b.max()>=len(names)):
        raise ValueError("Invalid surface block names or indices")
    if units not in SCALES:
        raise ValueError("Mesh units must be m, mm, cm, in or ft")
    if limit_bytes is not None and t.size*8+8*len(b)>limit_bytes:
        raise ValueError("Triangle coordinates and block labels alone exceed the memory budget")
    # File arrays belong to this call. User arrays may be reused, strided
    # or read-only. Scale them in a separate double-precision output.
    if not loaded:
        t = np.array(t,dtype=float,order='C',copy=True)
    check(cancel)
    if SCALES[units]!=1.:
        t *= SCALES[units]
    if not np.isfinite(t).all():
        raise ValueError("Surface coordinates must be finite")
    return t, np.asarray(b,int), names


def _symmetries(mesh,kind,options,cancel):
    if options.algorithm=='dihedral':
        from .dihedral import detect as detect_wedge
        wedge = detect_wedge(mesh,cancel)
        if wedge is None:
            raise ValueError("Dihedral reduction needs 3 to 32 repeated labeled sectors, a principal "
                             "axis and meridian mirrors without coincident faces. Use algorithm=auto")
        # The mesher cuts by both mirrors. Only proper rotations are
        # used to fold illumination or diagonalize the discrete system.
        return Symmetry(np.zeros(3)),wedge
    profile = None
    if (options.symmetry and not options.tip_refine and options.geometry_tolerance is None and
            options.prism_intervals is None and
            options.algorithm in ('auto','cyclic') and
            options.scratch_dir is None and options.precision!='mixed'):
        from .cyclic import detect_profile
        profile = detect_profile(mesh,cancel,junctions=kind in ('region','sheet'))
        if (profile is not None and options.algorithm=='auto' and
                not (options.smooth_rings or options.mirror_rings) and profile.count<24):
            profile = None
    sym = detect(mesh,cancel=cancel) if options.symmetry and profile is None else Symmetry(np.zeros(3))
    return sym,profile


def _model(t, b, names, blocks, materials, root, options, cancel, ghz):
    if blocks is None:
        blocks = {'*': {'minus': 'pec', 'plus': 'air'}}
    if not isinstance(blocks, dict) or set(blocks)-set(names)-{'*'}:
        raise ValueError(f"Block names do not match the file. Available names are {names}")
    specs = [blocks.get(name, blocks.get('*')) for name in names]
    if any(spec is None for spec in specs):
        raise ValueError("Specify both sides for every block or use a '*' default")
    if not isinstance(materials, dict):
        raise ValueError("Materials must be a dictionary of named media")
    if any(not isinstance(spec, dict) for spec in specs):
        raise ValueError("Each block must be a boundary object")
    coating = None
    if any('layers' in spec for spec in specs):
        t, b, specs, coating = regions.coat(t, b, specs, materials, weld=options.weld_m, cancel=cancel,
                                             miter_limit=options.miter_limit,layout=True,
                                             bevel_ratio=options.bevel_ratio)
    elif options.bevel_ratio is not None:
        raise ValueError("bevel_ratio requires layers on a PEC support")
    if options.prism_intervals is not None and coating is None:
        raise ValueError("prism_intervals needs the same automatic layers on the entire PEC surface. "
                         "Omit it for partial coverage, explicit interfaces or bare surfaces")
    if materials or any(spec.get('plus', 'air')!='air' or spec.get('minus','pec')!='pec'
                        for spec in specs if 'sheet' not in spec):
        # A bare sheet specification has the same meaning with or
        # without other objects in the scene. Name both sides explicitly
        # for a sheet embedded in a different host.
        specs = [dict(spec,minus='air',plus='air') if set(spec)=={'sheet'} else spec
                 for spec in specs]
        if any(set(spec)-{'sheet','impedance'}!={'minus','plus'} for spec in specs):
            raise ValueError("Transmission needs explicit minus and plus sides on every interface")
        for spec in specs:
            if 'impedance' in spec and (spec['minus']!='pec' or 'sheet' in spec):
                raise ValueError("An opaque impedance needs PEC on the minus side. Use a sheet between media")
            if 'sheet' in spec and 'pec' in (spec['minus'],spec['plus']):
                raise ValueError("A sheet needs two propagation media. Remove the sheet on a PEC wall")
        if options.prism_intervals is not None:
            from .prism_laws import media_at
            media = media_at(materials,root,ghz)
        else:
            media = regions.media_at(materials,root,ghz)
        pairs = regions.simplify(regions.sides(specs), media)
        if any(a==b=='pec' for a,b in pairs):
            raise ValueError("A PEC-to-PEC interface is not an exposed surface")
        keep = np.array([a!=other or 'sheet' in s for (a,other),s in zip(pairs,specs)])[b]
        if not keep.any():
            if not all(a=='air' for a,_ in pairs):
                raise ValueError("No boundary against the air exterior was found")
            return None
        selected, mapping = np.unique(b[keep], return_inverse=True)
        t, b = t[keep], mapping.ravel()
        keys = [(*pairs[i],i if 'sheet' in specs[i] or 'impedance' in specs[i] else -1)
                for i in selected]
        unique = list(dict.fromkeys(keys))
        indices = np.array([unique.index(key) for key in keys])
        if coating is not None:
            coating.simplify(selected,indices)
        b = indices[b]
        specs = [dict(specs[i] if i>=0 else {},minus=a,plus=other)
                 for a,other,i in unique]
        if any(s['plus']!='air' or s['minus']!=('air' if 'sheet' in s else 'pec')
               for s in specs):
            try:
                mesh,junction = regions.prepare_regions(t,b,specs,weld=options.weld_m,cancel=cancel)
            except ValueError as original:
                if not all(s['plus']=='air' and 'sheet' not in s and 'impedance' not in s for s in specs):
                    raise
                try:
                    mesh,junction,specs = regions.material_contacts(t,b,specs,options.weld_m,cancel)
                except ValueError as reason:
                    raise ValueError(f"{original}. Contact recovery failed. {reason}") from reason
            sym,profile = _symmetries(mesh,'region',options,cancel)
            if coating is not None and profile is None and options.symmetry:
                sym = detect(coating.base,cancel=cancel)
            t = mesh.triangles
            area = .5*norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])).sum()
            return Scene(mesh, sym, float(area), names, specs, media, Path(root), 'region',profile,coating)
    for spec in specs:
        if not isinstance(spec, dict):
            raise ValueError("Each block requires a boundary description")
        if 'sheet' in spec:
            if set(spec)-{'sheet', 'minus', 'plus'} or any(spec.get(key,'air')!='air' for key in ('minus','plus')):
                raise ValueError("A sheet needs air on both sides and sheet impedance in ohms")
        elif spec.get('minus')!='pec' or spec.get('plus')!='air' or set(spec)-{'minus','plus','impedance'}:
            raise ValueError("A closed skin needs minus=pec and plus=air, with optional impedance")
    sheet = np.array(['sheet' in spec for spec in specs])
    opaque = any('impedance' in spec for spec in specs)
    if sheet.any():
        kind = 'sheet'
        mesh = prepare_sheets(t, b, sheet, weld=options.weld_m, cancel=cancel,join=not opaque)
        orient_skin(mesh,sheet)
    else:
        kind = 'opaque' if opaque else 'pec'
        mesh = prepare_pec(t, b, weld=options.weld_m, cancel=cancel, join=not opaque)
        if kind=='pec' and mesh.joined and np.ptp(mesh.block):
            # Labels identify the input solids for contact recovery. No
            # impedance, coating, sheet or material change survives here.
            mesh.block.fill(0)
            mesh.notes.append("Removed artificial block seams on the joined bare PEC exterior")
    sym,profile = _symmetries(mesh,kind,options,cancel)
    t = mesh.triangles
    area = .5*norm(np.cross(t[:, 1]-t[:, 0], t[:, 2]-t[:, 0])).sum()
    return Scene(mesh, sym, float(area), names, specs, materials, Path(root), kind, profile)


def _memory_budget(options):
    """Respect both the user budget and any smaller Linux cgroup or host."""
    limit = int(options.memory_gb*1e9)
    if sys.platform=='linux':
        try:
            raw = Path('/sys/fs/cgroup/memory.max').read_text().strip()
            if raw.isdigit():
                limit = min(limit, int(int(raw)*.80))
            mem = Path('/proc/meminfo').read_text().split('MemAvailable:')[1].split()[0]
            limit = min(limit, int(mem)*800)
        except (OSError, IndexError, ValueError):
            pass
    if sys.platform=='win32':
        import ctypes as ct
        data = (ct.c_ulonglong*8)()
        data[0] = ct.sizeof(data)
        if ct.windll.kernel32.GlobalMemoryStatusEx(ct.byref(data)):
            limit = min(limit, int(data[2]*.8))
    return limit


def _dense_memory(size, rows, sizes, looks, threads):
    """Include array copies in the peak working set."""
    count = 2*looks
    entries = sum(s*s for s in sizes)
    raw = (min(slab_rows(size), rows)*size) if len(sizes)>1 else 0
    during_assembly = entries + raw + count*size*2
    remaining = entries
    during_solution = 0
    for n in sorted(sizes):
        during_solution = max(during_solution,remaining+n*n+count*(3*size+12*n))
        remaining -= n*n
    return int(1.08*16*max(during_assembly,during_solution)+100e6+600*size*threads)


def cost(size, rows, sizes, looks, threads, high):
    """Peak RAM and empirical wall estimate for ordinary dense assembly."""
    from .forecast import surface_seconds
    return (_dense_memory(size,rows,sizes,looks,threads),
            surface_seconds(size,rows,sizes,looks,threads,high))


def _exterior_sign(scene,mesh):
    if scene.kind=='region':
        return np.array([regions.incidence_sign(pair,'air') for pair in
                         regions.sides(scene.boundaries)])[mesh.block]
    if scene.kind=='sheet':
        return np.array([int('sheet' not in s) for s in scene.boundaries])[mesh.block]
    return np.ones(len(mesh.faces),np.int8)


def _preflight(scene, ghz, looks, options, cancel, progress,mono=True,mesh_cache=None,angular_grid=None,
               requested=None,rim_scan=None,mesh_ghz=None,mesh_index=None,*,memory_limit=None,sweep=0):
    start = perf_counter()
    k = 2*np.pi*1.e9*ghz/C0
    mesh_k = k if mesh_ghz is None else 2*np.pi*1.e9*mesh_ghz/C0
    if mesh_ghz is not None and (mesh_ghz<ghz or (scene.kind!='pec' and mesh_index is None)):
        raise ValueError("Shared band meshes need the shortest wavelength in the band")
    spacing, grading, minimum = options.settings()
    from . import transparent
    air_reference = transparent.plan(scene,options)
    if air_reference:
        options = replace(options,precision='double',compress_rhs=False)
    varying = spatial(scene.boundaries)
    layered_wall = scene.kind=='region' and any('impedance' in s for s in scene.boundaries)
    laws = SurfaceLaws(scene,ghz,cancel,dual_wall=options.dual_wall) if varying or layered_wall else None
    # The finite/PEC flags determine the number and connectivity of the
    # traces. Spatial impedances themselves enter at panel quadrature sites.
    values = boundary_values(scene, ghz) if laws is None else laws.active
    region = scene.kind=='region'
    free = np.array(['sheet' in spec for spec in scene.boundaries])
    attached = scene.kind=='sheet' and np.any(~free[scene.mesh.block])
    if options.prism_intervals is not None and (not region or scene.coating is None or
                                                free.any() or laws is not None):
        raise ValueError("prism_intervals requires a nonempty physical coating on a PEC support")
    if options.chief_points and scene.kind not in ('pec','opaque') and not attached:
        raise ValueError("CHIEF currently requires a closed PEC or opaque impedance skin")
    ratio = (max(wave_factor((values*sheet_scale(scene))[free],True),wave_factor(values[~free],False))
             if laws is None else laws.planned_ratio)
    screen = signed_media = None
    stronger = False
    reactive = laws.hard if laws is not None else any(
        (v.imag*376.73>200 and v.real*376.73<100) or
        (v.imag*376.73<-100 and v.real*376.73<20) for v in values)
    if region:
        used = set(v for pair in regions.sides(scene.boundaries) for v in pair)
        if any('sheet' in s for s in scene.boundaries):
            screen = [v if 'sheet' in s else None for v,s in zip(values,scene.boundaries)]
            if (options.minimum is None and options.quality=='standard' and reactive and
                    any(s['minus']==s['plus'] for s in scene.boundaries)):
                minimum = 4800
                stronger = True
        if options.prism_intervals is not None:
            from .prism_laws import planning_index
            material_index = planning_index(scene.mesh,regions.sides(scene.boundaries),
                                            scene.materials,cancel)
        else:
            material_index = max(float(np.sqrt(abs(eps*mu))) for name,(eps,mu) in scene.materials.items()
                                 if name in used)
            signed_media = regions.surface_modes(regions.sides(scene.boundaries),scene.materials)
        ratio *= material_index
        if signed_media is not None:
            if screen is not None or laws is not None or options.prism_intervals is not None:
                raise ValueError("Sign-changing regions need homogeneous transmission surfaces without "
                                 "sheets, impedance or prism_intervals")
            ratio = max(ratio,signed_media['index'])
    if mesh_index is not None:
        ratio = max(ratio,mesh_index)
    cyclic = scene.profile is not None
    lobed = options.algorithm=='dihedral'
    if lobed and not cyclic:
        raise ValueError("Dihedral reduction requires a verified rotational profile")
    if (options.algorithm=='cyclic' or options.smooth_rings or options.mirror_rings) and not cyclic:
        raise ValueError("Cyclic modes need complete, aligned polygon rings with uniform labels on every strip")
    def target(spacing,minimum):
        return min(2*np.pi*spacing/(mesh_k*ratio), math.sqrt(3.45*scene.area/minimum))
    h = target(spacing,minimum)
    survey_spacing,_,survey_count = _PROFILES['survey']
    survey_h = target(survey_spacing,survey_count)
    rings = slots = None
    rims = fin = None
    if cyclic and not lobed:
        # Resolve circumferential current variation on long strips.
        from .cyclic import circular_resolution,reduce_lines
        h *= .74
        survey_h *= .74
        profile = scene.profile
        lines = {}
        if not options.smooth_rings:
            profile,lines = reduce_lines(profile,h,cancel)
        profile,rings = circular_resolution(profile,h,mesh_k*ratio,options.smooth_rings,options.quality)
        if scene.kind=='pec':
            from .slots import grooves
            profile,slots = grooves(profile,h,mesh_k,
                                     options.gap_refine and options.quality!='survey',cancel)
        rings.update(lines)
        rings['mirror_rings'] = options.mirror_rings
        scene = replace(scene,profile=profile)
    elif options.fin_refine or (
            options.fin_refine is None and scene.kind=='pec' and options.quality=='standard' and
            options.minimum is None and options.spacing is None and options.grading is None):
        from .proximity import thin_rims
        bulk = h if options.spacing is not None else min(h,2*np.pi*.16/(mesh_k*ratio))
        # On verification the crease set must not get smaller just because
        # a thinner layer than the body has become resolvable in the bulk.
        rim_scan = max(bulk,rim_scan or 0.)
        rims,fin = thin_rims(scene.mesh,_exterior_sign(scene,scene.mesh),rim_scan,cancel)
        if rims is not None:
            fin.update(automatic=options.fin_refine is None,target_m=.42*bulk,scan_m=rim_scan)
            h = bulk
    from . import loop_tree
    electrical = scene.mesh.size*k
    low_support = (not region and laws is None and not np.any(values[~free]) and
                   np.all(values[free].real>=.1*abs(values[free])))
    if region:
        low_support = (laws is None and screen is None and signed_media is None and
                       options.prism_intervals is None)
    stable = loop_tree.select(options,electrical,low_support)
    guess = int(3.45*scene.area/h**2)
    if guess>450000:
        raise ValueError(f"About {guess:,} currents would exceed the surface mesh limit. Check units and frequency")
    sym = scene.symmetry
    mesh_sym = scene.profile if lobed else sym
    key = (h,grading,options.fit,cyclic,lobed,options.gap_refine,options.quality,options.tip_refine,
           (options.geometry_tolerance,mesh_k) if options.geometry_tolerance is not None else None,
           scene.profile.count if cyclic else 0,rim_scan if fin is not None else None,options.mirror_rings,
           mesh_k if slots is not None else None)
    reused = mesh_cache is not None and key in mesh_cache
    clearance = None
    geometry_seconds = 0.
    tips = None
    if progress:
        action = "Reusing mesh for" if reused else "Meshing"
        progress(f"{ghz:g} GHz, targeting {h:g} m edges. {action} about {guess:,} currents.")
    if reused:
        original,geometry,clearance,tips = mesh_cache[key]
        # Regional orientation can reverse faces in place. Diagnostics
        # also append notes specific to the operator at this frequency.
        m = replace(original,faces=original.faces.copy() if region else original.faces,
                    notes=original.notes.copy())
    else:
        if (not cyclic or lobed) and options.gap_refine:
            from .proximity import discover
            clearance = discover(scene.mesh,_exterior_sign(scene,scene.mesh),h,cancel,
                                 sag=.01 if options.quality=='fine' else .0225)
        sizing = clearance
        if rims is not None:
            from .proximity import RimSizing
            sizing = RimSizing(clearance,rims,h)
        if options.tip_refine:
            from .proximity import TipSizing
            from .remesh import cone_tips
            check(cancel)
            points = cone_tips(scene.coating.base if scene.coating is not None else scene.mesh)
            tips = dict(count=len(points))
            if len(points):
                sizing = TipSizing(sizing,points,h)
                tips.update(target_m=sizing.tip,growth=sizing.growth)
        def build(bounds):
            kwargs = dict(grading=grading,cancel=cancel,max_faces=max(50000,600000//mesh_sym.order),
                          clearance=bounds)
            if cyclic and not lobed:
                from .cyclic import ring_mesh
                candidate = ring_mesh(scene.profile,h,grading,cancel,local=True,kind=scene.kind,
                                      mirror=options.mirror_rings)
            elif region:
                target_scene = replace(scene,symmetry=mesh_sym) if lobed else scene
                candidate = regions.mesh_regions(target_scene,h,fit=options.fit,**kwargs)
            else:
                candidate = symmetric_mesh(scene.mesh,mesh_sym,h,**kwargs)
                if options.fit:
                    candidate = fit_surface(candidate,scene.mesh,mesh_sym,h,cancel,bounds)
            if lobed:
                from .dihedral import project_group
                candidate = project_group(candidate,mesh_sym,cancel)
            if (not cyclic or lobed) and not region:
                orient(candidate,allow_open=scene.kind=='sheet',junctions=scene.kind=='sheet')
            if len(contacts(candidate,cancel)):
                raise ValueError("The remeshed skin intersects itself. Reduce spacing or disable the surface fit")
            return candidate
        m,geometry,geometry_seconds = displacement.refine(
            scene.mesh,h,mesh_k,options.geometry_tolerance,sizing,build,cancel,progress)
        if mesh_cache is not None:
            mesh_cache.clear()
            mesh_cache[key] = replace(m,faces=m.faces.copy() if region else m.faces,
                                      notes=m.notes.copy()),geometry,clearance,tips
    geometry = displacement.describe(geometry,k)
    geometry['seconds'] = geometry_seconds
    dev = geometry['mesh_to_input']['center_m']
    if attached:
        orient_skin(m,free)
    cycle_center = None
    if (options.symmetry and scene.kind=='sheet' and free.all() and low_support and
            electrical<=.5 and not cyclic and not options.smooth_rings and not options.mirror_rings and
            (stable or options.algorithm=='auto' and loop_tree.compatible(options))):
        from .axis_cycle import lost
        cycle_center = lost(scene.mesh,m,cancel)
        if cycle_center is not None:
            stable = True
    if stable and region and options.symmetry:
        from .axis_cycle import lost
        cycle_center = lost(scene.mesh,m,cancel,oriented=True)
    frames = 3 if cycle_center is not None else 1
    if stable:
        # Keep the remeshing and the original exterior tests. A tree
        # need not transform into itself under a mirror or rotation.
        sym = Symmetry(np.zeros(3))
        cyclic = False
        if np.any(values):
            # A junction flux pairs the first incident half with every
            # other one. Make that shared half the least loaded. Then no
            # cancellation on a resistive panel is needed to express a
            # PEC-only current. Protect meshes reused at other frequencies.
            order = np.argsort(abs(values[m.block]),kind='stable')
            m = replace(m,faces=m.faces[order],block=m.block[order],notes=m.notes.copy())
        if requested is not None:
            looks = requested
        angular_grid = None
    prism = None
    def system(sym):
        nonlocal prism
        if stable and not region:
            kind = 'sheet' if np.any(values[m.block]) else 'pec'
            return surface_system(m,sym,k,kind,values,0.,options.quality=='fine')
        if options.prism_intervals is not None:
            from .prisms import load_system
            allowance = _memory_budget(options)
            if memory_limit is not None:
                allowance = min(allowance,memory_limit)
            result,prism = load_system(m,sym,k,scene.coating,regions.sides(scene.boundaries),
                                       scene.materials,options.prism_intervals,options.quality=='fine',
                                       allowance-sweep,cancel,progress)
            return result
        if region:
            return regions.transmission_system(m, sym, k, regions.sides(scene.boundaries),
                                               scene.materials, options.quality=='fine', cancel, screen, laws)
        if laws is not None:
            return laws.exterior(m,sym,k,options.quality=='fine')
        if attached:
            return mixed_surface(m,sym,k,values,free,options.quality=='fine',cancel,
                                 dual_wall=options.dual_wall)
        return surface_system(m, sym, k, scene.kind, values, options.share, options.quality=='fine',
                              dual_wall=options.dual_wall)
    from .symmetry import IncompatibleBasis
    try:
        operator, a, magnetic, parts = system(sym)
    except IncompatibleBasis as exc:
        m.notes.append(f"{exc}. Using full current basis on the symmetric mesh")
        if mono:
            looks = requested if requested is not None else looks*sym.order
        sym = Symmetry(sym.center)
        operator, a, magnetic, parts = system(sym)
    if options.near_tolerance is not None:
        for op in getattr(operator,'ops',[operator]):
            op.control_near(options.near_tolerance)
    if options.algorithm=='symmetric':
        if operator.share:
            raise ValueError("The combined-field equation is nonsymmetric. Use hierarchical or axial for metal. "
                             "Pure electric testing with share=0 is symmetric but vulnerable to resonances")
        for op in getattr(operator,'ops',[operator]):
            op.reciprocal()
    n = operator.size
    if stable and region:
        from .transmission_loops import check_skins
        regional_skins = check_skins(m,operator,cancel)
    modes = None
    if cyclic:
        from .cyclic import flux_orbits,plan as plan_cyclic
        try:
            modes = flux_orbits(m,scene.profile,operator,pair=lobed,cancel=cancel)
        except IncompatibleBasis as exc:
            if lobed or options.algorithm=='cyclic' or options.smooth_rings or options.mirror_rings:
                raise
            if laws is not None:
                # A full solve of a ring mesh can be unnecessarily large.
                # Replan without any symmetry on the usual unstructured mesh.
                full = replace(scene,profile=None,symmetry=Symmetry(np.zeros(3)))
                retry = _preflight(full,ghz,requested if requested is not None else looks,
                                   options,cancel,progress,mono,mesh_cache,angular_grid,requested,rim_scan,
                                   mesh_ghz,mesh_index,memory_limit=memory_limit,sweep=sweep)
                retry.diagnostics['notes'].append(f"{exc}. Replanned without cyclic symmetry")
                return retry
            cyclic = False
            m.notes.append(f"{exc}. Using full current basis on the rotational mesh")
    cut = angular_plan = None
    if cyclic:
        rows = len(modes.rows)
        sizes = [rows]*scene.profile.count
        mem, seconds = plan_cyclic(m,modes,k,looks,options.threads,options.quality=='fine',mono,
                                  options.angular_interpolation and air_reference is None)
    else:
        if angular_grid is not None and looks>=32:
            from .cuts import surface_plan
            cut,angular_plan = surface_plan(angular_grid,m,sym,k,looks,mono)
            if cut is not None:
                looks = angular_plan['estimated_looks']
        sizes = [len(q.rows) for q in parts]
        rows = len(row_plan(parts)[0])
        mem = _dense_memory(n,rows,sizes,looks,options.threads)
    alerts = []
    if prism is not None and 'tensor_check' in prism:
        from .prism_laws import warnings as prism_warnings
        prism_warnings(prism['tensor_check'],material_index,alerts,m.notes)
    elif prism is not None:
        m.notes.append("Experimental prism layer. Check the surface and thickness separately "
                       "against the transmission solver")
        estimate = prism['depth_check']
        if estimate['maximum']>estimate['threshold']:
            alerts.append(f"The flat layer reflection changed by {estimate['maximum']:.3g} in complex "
                          f"amplitude at {estimate['angle_deg']:g} degrees {estimate['polarization']}. "
                          "Increase prism_intervals or use surface transmission")
        shear = prism['shear_check']
        if shear['maximum_change']>shear['threshold']:
            alerts.append(f"Tilted prism edges can change normal reflection by "
                          f"{shear['maximum_change']:.3g} in complex amplitude on a flat stack. "
                          "Check the miter and compare with surface transmission")
    if laws is not None:
        if varying:
            m.notes.append("Spatial surface law in original axes. Coordinate alignment disabled")
        if layered_wall:
            m.notes.append("Opaque impedance currents coupled to the homogeneous material regions")
        if cyclic or sym.order>1:
            m.notes.append("Verified the integrated surface impedance under every symmetry generator")
        if laws.span>.25:
            alerts.append("Large variation of surface impedance within a panel. Refine the mesh or split blocks")
        if laws.ratio>1.01*laws.planned_ratio:
            alerts.append("The surface wave estimate grew after remeshing. Check a finer solution")
        if laws.hard:
            alerts.append("Reactive surface law. Check for surface waves at sharp edges")
    if scene.coating is not None and scene.coating.bevel is not None:
        alerts.append("Beveled coating at sharp edges. Check the modeled ridge and refine the current mesh")
    acute = regions.acute_wedges(m,regions.sides(scene.boundaries),cancel) if region else None
    if scene.coating is not None and norm(scene.coating.delta).max()>5.:
        alerts.append("Long coating miter at a sharp edge. Check the modeled tip against the physical part")
    elif acute is not None:
        alerts.append(f"An acute material edge opens to {acute['minimum_deg']:.3g} degrees. "
                      "Refine near the edge and check against a different mesh or independent solution")
    displacement.warnings(geometry,alerts)
    if not stable and not options.chief_points and ((scene.kind=='pec' and options.share==0) or
                                     (scene.kind=='opaque' and magnetic is None and not operator.share) or
                                     (attached and magnetic is None)):
        alerts.append("Pure EFIE on a closed conductor can excite spurious interior resonances")
    if attached and magnetic is not None:
        alerts.append("Sheet and impedance skin share the exterior. Check junction fields and "
                      "surface resonances against a finer solve")
    if (scene.kind=='opaque' or attached or layered_wall) and (
            laws.matched if laws else np.any(abs(values[~free]-1)<.03)):
        alerts.append("Nearly matched impedance. Small backscatter can be dominated by discretization error")
    if signed_media is not None:
        alerts.append("Lossy material with a nonpositive real coefficient. Surface waves and corners "
                      "can require more refinement. Check an independent solution")
        if signed_media['nearly_matched']:
            alerts.append("Nearly matched wave impedances at a sign change. A physical null can be "
                          "hidden by faceting and cancellation error")
    if region:
        if screen is not None:
            alerts.append("Conducting sheet in a material model. Check rim currents and resonances under refinement")
        if material_index>3:
            alerts.append("High material contrast. Check the fields with finer interior resolution")
        if air_reference:
            m.notes.append("Subtracting a transparent reference on the same basis. "
                           "Two full double-precision solves without RHS compression")
            if air_reference['minimum_imbalance']<.1 and mono:
                alerts.append("Similar electric and magnetic contrasts can cancel in backscatter. "
                              "Check a finer mesh and the volume solution")
            if air_reference['minimum_contrast']<1.e-7:
                alerts.append("Very small material contrast. Check the subtracted field with volume_cells")
        elif any(not callable(e) and 0<abs(e-1)+abs(u-1)<transparent.THRESHOLD
                 for e,u in scene.materials.values()):
            alerts.append("Weak material contrast. Subtraction of large currents may obscure the scattered field")
        mem += 16*n*(rows if len(sizes)==1 else min(slab_rows(n), rows))
        if cyclic:
            seconds *= len(scene.materials)
    if (not region and ratio>1.6) or (laws is None and reactive):
        alerts.append("Surface waves may return from the rims. Check a finer mesh")
    if k*h<.02 and not stable:
        alerts.append("Small electrical edges can degrade current conditioning")
    disk = transfer = 0
    if options.scratch_dir is not None:
        folder = Path(options.scratch_dir)
        if not folder.is_dir():
            raise ValueError("scratch_dir must name an existing local directory")
        from .blocked import blas
        blas(False)
        if options.precision!='double':
            blas(True)
        if options.algorithm not in ('hierarchical','axial','symmetric'):
            peak = max(sizes)
            disk = int(1.03*16*(sum(v*v for v in sizes)+peak**2)+8.e6)
            width = min(rows,slab_rows(n))
            active = max((2+int(region))*n*width,peak*max(512,slab_rows(peak)))
            mem = int(1.12*16*(active+2*looks*(3*n+12*peak))+110e6+600*n*options.threads)
            transfer = 16*sum(v*v*(6+v/512) for v in sizes)
    algorithm = 'disk' if disk else 'dense'
    hierarchy = None
    # Available host memory can move in either direction during a long
    # remesh. Honor the lower of the initial and post-mesh limits. Carry
    # that same limit through all workspace, paging and retention decisions.
    budget = _memory_budget(options)
    if memory_limit is not None:
        budget = min(budget,memory_limit)
    if budget<=sweep:
        raise ValueError("Remaining memory cannot hold the sweep. Split frequencies or directions")
    budget -= sweep
    requested_factor = 'loop_tree' if stable else options.algorithm
    if (not cyclic and not disk and requested_factor=='auto' and scene.kind=='pec' and
            options.precision=='auto' and options.share and options.rank_tolerance<=1.e-5):
        from .forecast import prefer_axial,effective_size
        if prefer_axial(sizes,np.ptp(m.points,axis=0),sym.axes,sym.swap,options.leaf_size):
            requested_factor = 'axial'
            m.notes.append(f"Automatic axial factor for elongated PEC. Effective sector size "
                           f"{effective_size(sizes):,.0f}")
    if stable:
        algorithm = 'loop_tree'
        # For a fixed transmitter the receive frames are streamed.
        source_looks = frames*looks if mono else frames
        mem = loop_tree.storage(n,looks+source_looks-(looks if mono else 1),options.threads)
        equation = "transmission" if region else "electric"
        m.notes.append(f"Dense low-frequency {equation} equation in a loop and tree basis. "
                       "Used double precision and direct incident columns without symmetry reduction")
        if region:
            m.notes.append("Removed the static curl between charge-free material currents")
        elif operator.sheet is not None:
            m.notes.append("Sheet loading applied separately with resistance-weighted current loops")
    elif cyclic:
        algorithm = 'dihedral' if lobed else 'cyclic'
    elif requested_factor in ('hierarchical','axial','symmetric') or (requested_factor=='auto' and not disk and
            not air_reference and
            mem>budget and n>4096):
        from .hierarchy import plan as plan_hierarchy
        hierarchy = plan_hierarchy(n,sizes,looks,options.threads,options.precision,options.rank_tolerance,
                                   options.leaf_size,budget,options.scratch_dir is not None,
                                   axial_rows=rows if requested_factor in ('axial','symmetric') else 0,
                                   symmetric=requested_factor=='symmetric',pack_scratch=options.pack_scratch,
                                   factor_tolerance=options.factor_tolerance)
        if options.factor_tolerance is not None:
            m.notes.append("Retaining the assembled operator for current correction. "
                           "The time estimate assumes full-width factors. Repeated reads may cost more")
        if options.pack_scratch:
            m.notes.append("Packed off-diagonal work arrays use 24-bit components. "
                           "Disk forecast assumes ordinary storage")
        hierarchy['cache_waves'] = options.cache_waves
        if options.defer_merges:
            hierarchy['defer_merges'] = True
            m.notes.append("Deferring strip merges to factorization. More temporary space may be needed")
        if options.projection_looks is not None:
            from .projection import workspace
            chunk = hierarchy['chunk']
            length = min(looks,options.projection_looks)
            hierarchy['projection_looks'] = options.projection_looks
            if length>chunk:
                extra = max(workspace(len(q.rows),len(q.lifts),length,chunk,n,max(sizes)) for q in parts)
                if options.factor_tolerance is not None:
                    extra += max(64*len(q.rows)*min(128,2*length*len(q.lifts)) for q in parts)
                hierarchy['projection_allowance'] = extra
                m.notes.append("Projected wave groups can shrink to fit RAM after each sector is factored")
            else:
                m.notes.append("Projection limit fits a single physical wave batch. Using ordinary substitution")
        if options.compress_joins:
            hierarchy['compress_joins'] = True
            m.notes.append("Trial low-rank substitution of distant columns during symmetric factorization")
        if (hierarchy['disk'] and options.cache_waves and len(sizes)>1 and
                hierarchy['chunk']<looks):
            hierarchy['wave_allowance'] = n*2*looks*16*(2 if operator.share or not mono else 1)
            hierarchy['disk'] += hierarchy['wave_allowance']
        disk = hierarchy['disk']
        if options.scratch_gb is not None and disk>options.scratch_gb*1e9:
            hierarchy['forecast_disk'] = disk
            disk = hierarchy['disk'] = int(options.scratch_gb*1e9)
            alerts.append(f"Scratch cap below {hierarchy['forecast_disk']/1e9:.2f} GB forecast. "
                          "Compressed blocks may exceed available storage")
        mem = hierarchy['estimate']
        algorithm = 'hierarchical' if requested_factor=='auto' else requested_factor
    timing_scale = 1.
    if not cyclic:
        from .forecast import surface_seconds,pec_scale
        seconds = surface_seconds(n,rows,sizes,looks,options.threads,options.quality=='fine',
                                  algorithm,options.precision,len(scene.materials) if region and not prism else 1)
        if stable:
            seconds = surface_seconds(n,n,[n],source_looks,options.threads,options.quality=='fine',
                                      'dense','double',2*len(operator.ops) if region else 2)
            seconds += 8.e-8*n*n+3.e-6*n*looks*frames
        if (not disk and not stable and scene.kind=='pec' and options.share and options.quality=='standard' and
                options.precision=='auto' and options.rank_tolerance==1.e-5 and mono):
            spans = sorted(np.ptp(m.points,axis=0))
            if spans[-1]>=4.*spans[-2]:
                timing_scale = pec_scale(algorithm,sizes)
                seconds *= timing_scale
        if algorithm=='disk':
            seconds += transfer/450e6
    if options.near_tolerance is not None:
        # Includes an allowance for refining close observation pairs.
        seconds += len(getattr(operator,'ops',[operator]))*rows*(.010+max(0.,-math.log10(options.near_tolerance)-3)*.004)
        if options.quality!='fine':
            seconds += 2.2e-7*n*rows
    sign = _exterior_sign(scene,m)
    thin_check = None
    if (not cyclic and not region and fin is None and not options.fin_refine and
            (scene.kind in ('pec','opaque') or attached) and
            h*mesh_k*ratio>2*np.pi*.16*(1.+1.e-12)):
        # On a coarse skin, a small algebraic residual says little about
        # the edge currents. Use the original triangles for this screen.
        # It must not change the mesh of an explicitly requested survey.
        from .proximity import thin_rims
        _,thin_check = thin_rims(scene.mesh,_exterior_sign(scene,scene.mesh),h,cancel)
        if thin_check is not None:
            thin_check['suggested_rim_m'] = thin_check.pop('target_m')
            thin_check['bulk_m'] = h
            if thin_check['minimum_m']<h:
                alerts.append(THIN_WALL)
    gap = None
    if clearance is not None:
        t = m.triangles
        gap = clearance.inspect(np.concatenate([t[sign>0],t[sign<0,::-1]]))
        if gap['maximum_fractional_change']>.25:
            alerts.append("A sampled air gap changed by over 25%. Refine the surface resolution")
    # Flat facing patches can have zero curvature and no central CAD
    # vertex. Inspect the finished surface even when fitting is disabled.
    from .slots import parallel_air
    facing_air = parallel_air(m,sign,h,k,cancel)
    if slots is not None:
        if not slots['enabled']:
            alerts.append("Deep rectangular air groove without lip refinement. "
                          "Use standard or fine quality with gap_refine=true")
        elif slots['limited']:
            alerts.append("Narrow groove. The width limits lip grading. "
                          "Check finer meridian and angular resolution")
        elif any(abs(np.cos(2*np.pi*d*k/mesh_k))<.25 for d in slots['depths_wavelengths']):
            alerts.append("The groove depth is near an odd quarter wavelength. "
                          "Check for a slot resonance with a finer grid and nearby frequencies")
    if facing_air is not None and facing_air['warn'] and slots is None:
        alerts.append("Broad facing surfaces across a narrow air gap. "
                      "Resolve the opening and check for resonant fields on a finer mesh")
    count = options.interior_points+options.chief_points if np.any(sign) else 0
    mem_probes = 0
    smooth_input = None
    if options.smooth_check:
        from .smooth import screen as check_cad, estimate as smooth_budget
        if cyclic or stable or laws is not None or air_reference or not mono:
            raise ValueError("smooth_check needs a direct, monostatic triangle solve without "
                             "cyclic modes, spatial wall laws, loop_tree or air_reference")
        smooth_input = check_cad(scene,values,cancel)
        extra_bytes,extra_seconds = smooth_budget(len(scene.mesh.faces),len(m.faces),n,looks)
        mem_probes += extra_bytes
        seconds += extra_seconds
    power_plan = None
    if air_reference:
        # Two serial factorizations share the mesh and electric/magnetic maps.
        # Hold the reference field and optionally one incident current pair.
        seconds *= 2.
        mem_probes += 16*(4*max(requested or 0,looks)+2*n*bool(options.power_check))
        if air_reference['regions']>1:
            mem_probes += 512*n*air_reference['regions']
    if options.power_check:
        from .power import plan as power_grid
        power_plan = power_grid(k,np.ptp(m.points,axis=0),options.power_check,n,fit=options.chief_points)
        mem_probes += power_plan['workspace_bytes']
        seconds += frames*power_plan['samples']*n*1.9e-7*4/min(options.threads,4)
    if count:
        mem_probes += 3*count*16*(n*(3 if cyclic else 1)+max(sizes)+2*looks)
        if options.chief_points:
            extra = 3*options.chief_points
            mem_probes += 16*extra*(8*max(sizes)+4*looks+3*extra+3*count)
            seconds += 2.*extra*3.e-10*sum(len(q.lifts)*len(q.rows)**2 for q in parts)
    if prism is not None:
        mem_probes += operator.locations.nbytes
    load = getattr(operator,'load',None)
    if load is not None:
        mem_probes += load.indptr.nbytes+load.indices.nbytes+load.data.nbytes
    if mem_probes:
        mem += mem_probes
        if hierarchy is not None:
            hierarchy['reserve'] += mem_probes
            hierarchy['allocate'] -= mem_probes
            hierarchy['factor_allocate'] -= mem_probes
            hierarchy['solve_allocate'] -= mem_probes
            hierarchy['estimate'] += mem_probes
    if hierarchy is not None and disk:
        from .hierarchy import plan_factor_disk
        if plan_factor_disk(hierarchy,budget,mem_probes):
            mem = hierarchy['estimate']
            excess = hierarchy['in_memory_forecast']-mem
            transfers = 2+math.ceil(looks/hierarchy['chunk'])
            seconds += excess*transfers/450e6
            alerts.append("The estimated factors exceed RAM. Completed blocks can move to disk. "
                          "Large ranks or dense fallback can still exceed the working budget")
        if 'forecast_disk' in hierarchy and hierarchy.get('axial') and mem<=budget:
            retained = min(hierarchy['allocate'],hierarchy['factor_allocate'],hierarchy['solve_allocate'],
                           hierarchy['forecast_disk']-disk)
            hierarchy['ram_retention_limit'] = max(0,int(retained))
            mem = hierarchy['estimate'] = min(budget,mem+hierarchy['ram_retention_limit'])
        # Additional projection and caching space is optional. It shrinks
        # before use and cannot force resident blocks into secondary storage.
        if options.correction_cache_gb is not None:
            hierarchy['correction_cache_bytes'] = int(1.e9*options.correction_cache_gb)
        optional = hierarchy.get('projection_allowance',0)+hierarchy.get('correction_cache_bytes',0)
        if optional and mem<=budget:
            mem = hierarchy['estimate'] = min(budget,mem+optional)
    info = dict(ghz=float(ghz), target_m=h, algorithm=algorithm, hierarchy=hierarchy, dof=n, rows=rows,
                budget_bytes=budget+sweep, sweep_bytes=sweep,
                sectors=scene.profile.count if cyclic else sym.order, sizes=sizes,
                estimated_bytes=mem+sweep, estimated_seconds=seconds, estimated_disk_bytes=disk,
                max_centroid_error_m=dev,
                geometry_change=geometry,
                mesh_seconds=perf_counter()-start, mesh_reused=reused, notes=m.notes, alerts=alerts)
    if stable:
        info['loop_tree'] = dict(electrical_size=electrical,
                                 resistive_sheet=not region and operator.sheet is not None)
        if region:
            info['loop_tree']['regional_skins'] = regional_skins
        if cycle_center is not None:
            info['axis_cycle'] = dict(frames=frames,working_center_m=cycle_center.tolist())
            info['notes'].append("The generated mesh lost a labeled axis symmetry. "
                                 "Averaging three rotated reactions with one factorization")
    if acute is not None:
        info['acute_wedges'] = acute
    if prism is not None:
        info['prisms'] = prism
        info['estimated_bytes'] = max(info['estimated_bytes'],prism['setup_bytes']+sweep)
    if h>survey_h*(1.+1.e-12):
        info['survey_target_m'] = survey_h
        alerts.append(COARSE_TARGET)
    if air_reference:
        info['air_reference'] = air_reference
    if timing_scale!=1.:
        info['in_core_time_scale'] = timing_scale
    if mesh_ghz is not None:
        info['mesh_ghz'] = float(mesh_ghz)
    if power_plan is not None:
        info['power_plan'] = power_plan
    if laws is not None:
        info['surface_law'] = laws.describe()
    if options.dual_wall and np.any(values[~free]):
        info['dual_wall'] = True
    if signed_media is not None:
        info['sign_changing_media'] = signed_media
    if stronger:
        info['reactive_minimum'] = minimum
        info['notes'].append("Raised the resolution minimum for a reactive sheet in a material region")
    if lobed:
        info['dihedral'] = dict(order=mesh_sym.count,mesh_copies=mesh_sym.order,
                                 maximum_mismatch_m=mesh_sym.error,working_axis=mesh_sym.axis,
                                 working_phase_rad=mesh_sym.phase)
    if rings is not None:
        info['rings'] = rings
        if rings.get('chains'):
            info['notes'].append(f"Replaced {rings['chains']} oversampled straight runs along the meridian. "
                                 f"Kept {rings['mesh_strips']} of {rings['input_strips']} strips before subdivision")
        if rings['assume_circular']:
            info['notes'].append(f"Assumed circular rings and meshed {rings['mesh_sides']} sides from "
                                 f"{rings['input_sides']}. Original meridian retained")
        else:
            info['notes'].append(f"If the rings represent circles, the largest radial deficit is "
                                 f"{rings['input_sag_m']:.4g} m. The original polygon is preserved")
    if gap is not None:
        info['clearance'] = gap
    if facing_air is not None:
        info['opposed_air'] = facing_air
    if slots is not None:
        info['grooves'] = dict(slots,depths_wavelengths=[v*k/mesh_k for v in slots['depths_wavelengths']])
        if slots['extra_rings']:
            info['notes'].append(f"Graded {slots['count']} rectangular grooves with "
                                 f"{slots['extra_rings']} additional meridian stations")
    if thin_check is not None:
        info['thin_wall_check'] = thin_check
    if tips is not None:
        info['tip_refinement'] = tips
        info['notes'].append(f"Graded {tips['count']} isolated tips identified before symmetry cuts" if
                             tips['count'] else "No isolated tips found outside creases and seams")
    if fin is not None:
        info['fin_refinement'] = fin
        info['notes'].append(f"Graded {fin['lines']} creases beside thin walls. "
                             f"Smallest inward ray {fin['minimum_m']:.4g} m")
    elif options.fin_refine:
        info['notes'].append("Ring mesh uses meridian grading" if cyclic and not lobed else
                             "No thin wall with a sharp rim found on the closed exterior")
    if cut is not None:
        info['angular_plan'] = angular_plan
        info['notes'].append("Estimates assume the interpolation checks pass. A failure replans the direct grid")
    if smooth_input is not None:
        info['smooth_check'] = dict(workspace_bytes=extra_bytes,estimated_seconds=extra_seconds)
        info['notes'].append("Test input curvature on a smooth surface. The field stays on the solver mesh")
    return Prepared(m, k, h, operator, a, magnetic, parts, sym, info, alerts,modes,count,sign,cut,smooth_input)


def _run(p, r, pol, transmitter, options, cancel, progress=None):
    if 'air_reference' in p.diagnostics:
        from .transparent import solve_pair
        return solve_pair(p,r,pol,transmitter,options,cancel,progress,_current)
    return _current(p,r,pol,transmitter,options,cancel,progress)


def _current(p, r, pol, transmitter, options, cancel, progress, *, capture=None,subtract=None):
    stats = Stats(progress=progress if p.diagnostics['estimated_seconds']>30. else None)
    started = perf_counter()
    mono = transmitter is None
    k = p.k
    evaluated = len(r)
    probes = None
    if p.probe_count:
        from .interior import Interior
        probes = Interior(p,options.threads,stats,cancel)
        if not len(probes.x):
            probes = None
            p.alerts.append("Could not place a reliable interior field check")
    observer = probes
    power = None
    stable = 'loop_tree' in p.diagnostics
    if options.power_check and not stable:
        from .power import SurfacePower
        power = observer = SurfacePower(p,probes,options.threads,stats,cancel)
    if stable and 'regional_skins' in p.diagnostics['loop_tree']:
        from .transmission_loops import solve as solve_low
        z = solve_low(p,r,pol,transmitter,options,stats,probes,cancel,capture=capture,subtract=subtract)
    elif stable:
        from .loop_tree import solve as solve_low
        z = solve_low(p,r,pol,transmitter,options,stats,probes,cancel)
    elif p.modes is not None:
        from .cyclic import cyclic_fields
        z,evaluated,active = cyclic_fields(p.mesh,p.electric,p.magnetic,p.operator,p.modes,
                                            r,pol,transmitter,options.threads,stats,cancel,
                                            options.angular_interpolation,observer)
        p.diagnostics.update(active_modes=active,angular=stats.angular)
        if stats.modal is not None:
            p.diagnostics['dihedral'].update(stats.modal)
        stats.factors = ['double-cyclic']*(stats.modal['factors'] if stats.modal is not None else active)
    else:
        # Fit points are deliberately spread over the body and need
        # not respect its mirrors. Preserve every original illumination.
        if mono and not options.chief_points:
            r, pol, unfold = fold_looks(p.symmetry, k, r, pol)
        if observer is not None:
            observer.incident(r,pol) if mono else observer.incident(*transmitter)
        constraints = None
        if options.chief_points:
            from .interior import InteriorFit
            constraints = InteriorFit(probes,p,options.chief_points,len(r),power)
        args = dict(magnetic=p.magnetic,threads=options.threads,cancel=cancel)
        def batch(sl):
            start = perf_counter()
            if mono:
                b,w = waves(p.mesh,p.electric,k,r[sl],pol[sl],share=p.operator.share,**args)
            else:
                b = waves(p.mesh,p.electric,k,*transmitter,share=p.operator.share,**args)[0]
                w = waves(p.mesh,p.electric,k,r[sl],pol[sl],**args)[1]
            stats.record('excitation',start)
            return b,w
        observe = observer.observe if observer is not None else None
        surface_test = None
        if p.smooth is not None:
            from .smooth import Check
            surface_test = Check(p,len(r),cancel)
            observe = surface_test.observer(observe)
        from .disk import Files
        files = Files(options.scratch_dir,cancel) if options.scratch_dir is not None else None
        try:
            z = solve_blocks(p.operator, p.blocks, None, None, threads=options.threads, mono=mono, cancel=cancel,
                             stats=stats, compress_rhs=options.compress_rhs, precision=options.precision,files=files,
                             hierarchy=p.diagnostics['hierarchy'],wave_batch=batch,looks=len(r),
                             constraints=constraints,
                             observe=observe)
        finally:
            if files is not None:
                files.close()
        if mono and not options.chief_points:
            z = unfold(z)
            if surface_test is not None:
                surface_test.evaluate(z,unfold)
        evaluated = len(r)
        if observer is not None:
            observer.finish()
    if probes is not None:
        probes.report(p)
    if power is not None:
        if capture is not None:
            capture.update(current=power.current,direction=power.direction,basis=power.basis)
        else:
            if subtract is not None:
                if (not np.array_equal(power.direction,subtract['direction']) or
                        not np.array_equal(power.basis,subtract['basis'])):
                    raise ValueError("The two air_reference power checks used different incident frames")
                power.current -= subtract['current']
            power.report()
    if subtract is not None:
        z = z-subtract['field'][:,[0,2,3,1]].reshape(z.shape)
    if p.modes is not None and capture is None and 'surface_law' not in p.diagnostics:
        from .cyclic import mirror_check
        test = mirror_check(p.modes.profile,r,pol,transmitter,z,cancel)
        p.diagnostics['mirror_check'] = test
        if test['above_minus80_db']:
            hint = ("Check mesh and angular sampling" if options.mirror_rings or stats.modal else
                    "Try mirror_rings=true to preserve angular symmetry")
            p.alerts.append(f"Cross-polar leakage above −80 dB of peak at "
                            f"{test['above_minus80_db']} mirror-plane directions. {hint}")
    if mono and capture is None:
        mismatch = float(np.max(abs(z[:, 0, 1]-z[:, 1, 0]))/max(np.max(abs(z)), 1.e-100))
        p.diagnostics['reciprocity_relative_peak'] = mismatch
        if mismatch>.003:
            p.alerts.append('Cross-polar reciprocity mismatch exceeds 0.3% of peak')
    if stats.hierarchy is not None:
        guard = stats.hierarchy
        summary = p.diagnostics['hierarchy']
        summary.update(piece_bytes=stats.piece_bytes,factor_bytes=stats.hierarchy_bytes,
                       factor_profile=stats.factor_detail,
                       peak_workspace=guard.peak,peak_by_phase=guard.high_water,
                       max_rank=guard.rank,low_rank_blocks=guard.compressed,
                       dense_strips=guard.dense,max_remainder=guard.remainder)
        if hasattr(guard,'defect'):
            summary['current_correction'] = guard.defect
        if guard.row_interpolation['attempts']:
            summary['row_interpolation'] = guard.row_interpolation
        if summary.get('compress_joins'):
            summary['responses'] = guard.responses
        if guard.reciprocal['attempts'] or guard.reciprocal['memory_skips']:
            summary['reciprocal_leaves'] = guard.reciprocal
        if stats.wave_cache:
            summary['wave_cache'] = stats.wave_cache
        if stats.projection_groups:
            summary['projection_groups'] = stats.projection_groups
        if stats.scratch_io:
            summary['scratch_io'] = stats.scratch_io
            summary['displaced_factors'] = guard.factor_disk
        p.diagnostics['residual_type'] = 'independent signed row projection'
        if stats.axial is not None:
            summary.update(axial=stats.axial)
            if stats.axial.get('enabled'):
                p.diagnostics['residual_type'] = 'signed projection of directly integrated sample rows'
                p.diagnostics['notes'].append("Separated interactions checked on held-out columns and rows")
            else:
                p.diagnostics['notes'].append(stats.axial['reason'])
        if stats.residual>5.e-5:
            p.alerts.append("Projected current residual exceeds 5e-5. Tighten the rank tolerance")
        p.diagnostics['notes'].append("Compressed solve. Residual check uses an independent random projection")
    else:
        p.diagnostics['residual_type'] = 'scaled loop and tree' if stable else 'full'
    if options.near_tolerance is not None:
        data = [op.near_report() for op in getattr(p.operator,'ops',[p.operator])]
        p.diagnostics['near_integrals'] = data
        failed = sum(d['unresolved'] for d in data)
        if failed:
            worst = max(d['maximum_change'] for d in data)
            p.alerts.append(f"{failed} close pair evaluations missed the integration tolerance. "
                            f"Largest relative change {worst:.3g}. Refine the mesh")
    if stats.minimum_pivot<1e-7:
        p.alerts.append('A very small LU pivot suggests ill-conditioning')
    p.diagnostics.update(times=stats.seconds, relative_residual=stats.residual,
                         pivot_ratio=stats.minimum_pivot, columns=stats.solved_columns,
                         nonzero_columns=stats.incident_columns, incident_error=stats.rhs_error,
                         factors=stats.factors, corrections=stats.corrections, fallbacks=stats.fallbacks,
                         independent_looks=evaluated, seconds=perf_counter()-started)
    return z[:, [0, 1, 0, 1], [0, 1, 1, 0]]


def _one_grid(scene,ghz,looks,choice,cache,az,el,local,r,pol,tx,limit,plan,progress,cancel,rim_scan=None,
              mesh_ghz=None,joint=False,mesh_index=None,previous=None,sweep=0,defer=False):
    """Budget each surface attempt before allocating matrix storage."""
    grid = None
    if (choice.angular_interpolation and not (choice.chief_points or choice.verify or choice.strict or choice.smooth_check) and
            (choice.frequency_tolerance is None or joint) and
            not (scene.kind=='pec' and choice.share==0.)):
        grid = az,el,local
    failed = None
    while True:
        p = _preflight(scene,ghz,looks,choice,cancel,progress,tx is None,cache,grid,len(r),
                       rim_scan,mesh_ghz,mesh_index,memory_limit=limit,sweep=sweep)
        info = p.diagnostics
        if choice.verify or choice.strict:
            info['surface_resolution'] = surface_resolution(p.mesh,cancel)
            if previous is not None:
                compare_surfaces(previous,info)
        limit = info['budget_bytes']
        mem, seconds = info['estimated_bytes'], info['estimated_seconds']
        if progress:
            progress(f"{ghz:g} GHz, {info['dof']:,} currents, {info['sectors']} sectors. "
                     f"Estimated {mem/1e9:.2f} GB and {seconds:.1f} s before assembly.")
            if p.cut is not None:
                ap = info['angular_plan']
                progress(f"Checking {ap['estimated_looks']:,} independent directions "
                         f"for a {ap['requested']:,}-look grid.")
        disk = info['estimated_disk_bytes']
        if disk and progress:
            progress(f"Temporary disk budget {disk/1e9:.2f} GB. Speed depends on local storage.")
        stops = []
        if disk and disk>shutil.disk_usage(choice.scratch_dir).free:
            stops.append(f"Disk factors require {disk/1e9:.2f} GB of free temporary space")
        if mem>limit:
            stops.append(f"Estimated {mem/1e9:.2f} GB exceeds available budget {limit/1e9:.2f} GB")
        info['alerts'].extend(stops)
        if info['alerts']:
            info['preflight_alert_count'] = len(info['alerts'])
            if progress:
                for alert in info['alerts']:
                    progress(f"Warning at {ghz:g} GHz. {alert}")
        if stops and not plan:
            raise ValueError(". ".join(stops))
        if defer:
            # Verification disables angular interpolation. Hold the
            # prepared discretization, without assembling any matrix.
            if p.cut is not None:
                raise RuntimeError("Cannot defer an interpolated grid")
            return p,info,p.k
        if plan:
            return None,info,p.k
        if p.cut is None:
            value = _run(p,r,pol,tx,choice,cancel,progress)
            if failed is not None:
                info['angular'] = failed['angular']
                info['angular_plan'] = failed['angular_plan']
                info['angular']['attempt_s'] = failed['seconds']
                info['angular']['attempt_looks'] = failed['independent_looks']
                info['notes'].append("Angular interpolation failed a check. Evaluated the requested grid directly")
            return value,info,p.k
        from .cuts import sample
        def evaluate(d,e):
            if local is not None:
                d,e = local.apply(d,e)
            return _run(p,d,e,tx,choice,cancel,progress)
        started = perf_counter()
        value,info['angular'] = sample(p.cut,evaluate,cancel,band_tolerance=choice.frequency_tolerance)
        elapsed = perf_counter()-started
        info['times']['interpolation'] = max(0.,elapsed-info['seconds'])
        info['seconds'] = elapsed
        if value is not None:
            return value,info,p.k
        if progress:
            progress("Angular checks failed. Replanning the direct sweep.")
        check(cancel)
        failed,grid = info,None
        del p


def solve(mesh, frequencies, azimuths, elevations=(0.,), *, units='m', blocks=None,
          materials=None, transmitter=None, options=None, progress=_tell, cancel=None,
          plan=False, root='.', resume_dir=None):
    """Compute a Cartesian radar grid. Frequencies in GHz and angles in degrees.

    Input is a path, a (N,3,3) triangle array, or (triangles, labels, names).
    For bistatic runs give the fixed (azimuth, elevation) transmitter in degrees.
    A true cancellation callback raises InterruptedError. plan=True returns
    diagnostics without allocating a dense system. Set resume_dir to an
    explicit local checkpoint folder for a direct frequency sweep.
    """
    if options is not None and not isinstance(options,(dict,Options)):
        raise ValueError("Use an Options object or a dictionary for options")
    opts = Options(**options) if isinstance(options, dict) else (options or Options())
    opts.settings()
    if opts.smooth_check and (transmitter is not None or opts.frequency_tolerance is not None or
                              opts.chief_points or opts.prism_intervals is not None or
                              opts.algorithm in ('cyclic','dihedral','loop_tree')):
        raise ValueError("smooth_check needs a monostatic triangle problem with direct frequencies, "
                         "without CHIEF or prism layers")
    if opts.solid_order is not None:
        opts = replace(opts,solid_order=tuple(opts.solid_order))
    if opts.ring_extrapolate:
        if (not opts.smooth_rings or transmitter is not None or opts.quality!='standard' or
                any(v is not None for v in (opts.spacing,opts.grading,opts.minimum,opts.frequency_tolerance))
                or opts.band_mesh or opts.share==0.):
            raise ValueError("ring_extrapolate needs smooth_rings=true on a monostatic PEC body, "
                             "automatic standard mesh sizes, positive share and direct frequencies")
        opts = replace(opts,verify=True)
    if opts.scratch_dir is not None:
        opts = replace(opts,scratch_dir=Path(root)/opts.scratch_dir)
    freq, az, el = [axis(v, name) for v, name in zip((frequencies, azimuths, elevations),
                                                     ('frequencies', 'azimuths', 'elevations'))]
    if np.any(freq<=0) or np.any(abs(el)>90):
        raise ValueError("Use positive frequencies and elevations between -90 and 90 degrees")
    if any(len(np.unique(x))!=len(x) for x in (freq, az, el)):
        raise ValueError("Grid axes may not contain duplicates")
    if transmitter is not None:
        tx = axis(transmitter, 'transmitter')
        if len(tx)!=2 or abs(tx[1])>90:
            raise ValueError("Specify one transmitter azimuth and elevation in degrees")
        transmitter = tuple(map(float, tx))
    check(cancel)
    shape = (len(az), len(el), len(freq), 4)
    from .volume import solve_volume, variable
    if materials is not None and not isinstance(materials, dict):
        raise ValueError("Materials must be a dictionary of named media")
    if materials and any(not isinstance(n,str) or not n for n in materials):
        raise ValueError("Use a nonempty string for each material name")
    if isinstance(blocks,dict):
        for spec in blocks.values():
            if not isinstance(spec,dict):
                raise ValueError("Each block must be a boundary object")
            if any(k in spec and not isinstance(spec[k],str) for k in ('minus','plus')):
                raise ValueError("Use material names for the minus and plus sides")
    if opts.projection_looks is not None and transmitter is not None:
        raise ValueError("projection_looks requires a monostatic sweep")
    variable_bulk = variable(materials or {})
    constant_laws = []
    allow_homogeneous = (variable_bulk and opts.volume_cells is None and opts.volume_extrapolate is None
                         and opts.prism_intervals is None and opts.volume_iteration=='auto')
    if allow_homogeneous:
        from .spatial import homogeneous
        materials,constant_laws = homogeneous(materials)
        if constant_laws:
            variable_bulk = False
            if progress:
                progress("All bulk tensors are constant and isotropic. Using the homogeneous surface solver.")
    sampled_layer = variable_bulk and opts.prism_intervals is not None
    volume = (variable_bulk and not sampled_layer) or opts.volume_cells is not None
    if sampled_layer:
        if opts.band_mesh or opts.frequency_tolerance is not None:
            raise ValueError("Spatial prism materials need direct frequencies without a shared band mesh")
        # Tensor components and all spatial coordinates are defined in
        # the original axes. Symmetry is tested on the assembled matrix.
        opts = replace(opts,align=False)
    extra = opts.volume_extrapolate
    if extra is None:
        extra = opts.volume_cells is None and opts.quality!='survey'
    # Verification keeps the fine field, complex difference and dB change.
    # Conservatively budget two grids when automatic extrapolation is possible.
    from .forecast import sweep_bytes
    sweep = sweep_bytes(shape,opts.verify or opts.strict or (volume and extra))
    initial_limit = _memory_budget(opts)
    if sweep>initial_limit//3:
        raise ValueError(f"The output grid and sweep workspace need about {sweep/1e9:.3g} GB, "
                         "over a third of the memory budget. Split frequencies or directions")
    t, labels, names = _input(mesh,units,cancel,initial_limit-sweep)
    checkpoints = None
    if resume_dir is not None:
        if opts.frequency_tolerance is not None:
            raise ValueError("Resume stores independent frequencies. Omit frequency_tolerance or resume_dir")
        if not plan:
            # Keep the checkpoint job independent of edits to the caller's
            # arrays or material dictionaries during a progress callback.
            from copy import deepcopy
            blocks, materials = deepcopy((blocks, materials))
            az, el, freq, labels = (a.copy() for a in (az, el, freq, labels))
            from .checkpoint import Checkpoints
            checkpoints = Checkpoints(resume_dir,(t,labels,names),blocks,materials,opts,
                                      (az,el,freq),transmitter,root,cancel,progress)
    partition = None
    if opts.solid_order is not None:
        from .solids import resolve
        if progress:
            progress("Cutting closed solids in the requested block order.")
        t,labels,names,blocks,partition = resolve(t,labels,names,blocks,materials or {},
                                                 opts.solid_order,opts.weld_m,cancel)
        exposed = {m for s in blocks.values() for m in s.values()}
        if materials and set(materials)-exposed:
            partition['unused_materials'] = sorted(set(materials)-exposed)
            materials = {k:v for k,v in materials.items() if k in exposed}
            volume = variable(materials) or (opts.volume_cells is not None and bool(materials))
            if not materials:
                opts = replace(opts,volume_cells=None,volume_extrapolate=None)
        if progress:
            progress(f"Found {len(names)} material pairs on {len(t)} triangles after cutting.")
            if partition.get('shielded_faces'):
                progress(f"Excluded {partition['shielded_faces']} faces sealed inside PEC.")
    from .grid_data import prepare_grids
    blocks,materials,grid_bytes = prepare_grids(blocks,materials,root,cancel)
    if grid_bytes:
        sweep += grid_bytes
        if sweep>=initial_limit:
            raise ValueError(f"Material grids and sweep storage need {sweep/1e9:.3g} GB before assembly. "
                             "Reduce the property grids or increase available memory")
        if progress:
            progress(f"Reserved {grid_bytes/1e6:.3g} MB for sampled material grids.")
    if (allow_homogeneous and volume and
            any(isinstance(v,dict) and ('axis' in v or 'grid' in v)
                for b in materials.values() if isinstance(b,dict) for v in b.values())):
        # Only after the file layout and memory checks can we examine
        # every knot. Keep the original geometry, units and region names
        # for the coverage test even if a later solve uses local axes.
        from .spatial import support
        materials,constant_laws = homogeneous(
            materials,bounds=support(t,labels,names,blocks,cancel))
        if constant_laws:
            volume = False
            if progress:
                progress("Every bounded bulk law is uniform and isotropic. Using the homogeneous surface solver.")
    auto_volume = False
    if not volume and not constant_laws and transmitter is not None and materials:
        from . import mean_field
        if mean_field.candidate(t,blocks,materials,root,opts,freq):
            # Nondispersive. The largest frequency bounds both grid sizes
            # and power samples. Test the complete sweep storage with it.
            reserve = sweep_bytes(shape,opts.verify or opts.strict or extra)
            if reserve<=initial_limit//3:
                try:
                    trial = solve_volume(t,labels,names,blocks,materials,root,opts,
                                         np.array([freq.max()]),az,el,transmitter,
                                         True,None,cancel,initial_limit,_compare,sweep=reserve)
                except ValueError:
                    # The ordinary surface solver can still handle some
                    # domains that do not admit a useful Cartesian grid.
                    trial = []
                auto_volume = mean_field.feasible(trial,initial_limit)
            if auto_volume:
                volume,sweep = True,reserve
                if checkpoints is not None:
                    checkpoints.distinguish('weak-volume')
                if progress:
                    progress("Weak uniform medium at small electrical size. Using bistatic volume currents.")
            elif progress:
                progress("Automatic volume grid unavailable or too large. Keeping transmission surfaces.")
    if volume and opts.smooth_check:
        raise ValueError("smooth_check needs a surface solve with homogeneous bodies")
    if volume and (opts.projection_looks is not None or opts.defer_merges):
        raise ValueError("projection_looks and defer_merges require compressed surface solves")

    def include_grids(result):
        if auto_volume:
            for item in (result if plan else result.diagnostics):
                item['automatic_weak_volume'] = True
                item['notes'].append("Automatic volume method for weak bistatic scattering. "
                                     "Set air_reference=true for a surface comparison")
        if constant_laws:
            for item in (result if plan else result.diagnostics):
                item['constant_bulk_properties'] = constant_laws.copy()
                item.setdefault('notes',[]).append("Exactly constant isotropic tensors reduced to scalar properties")
        if partition is not None:
            for item in (result if plan else result.diagnostics):
                item['solid_partition'] = partition
        if grid_bytes:
            for item in (result if plan else result.diagnostics):
                if item.get('shielded_bulk'):
                    continue
                item['material_grid_bytes'] = grid_bytes
                if 'coarser' in item:
                    item['coarser']['material_grid_bytes'] = grid_bytes
        return result

    policy = None
    if opts.frequency_tolerance is not None or opts.band_mesh:
        from .band_laws import inspect
        if volume:
            raise ValueError("Band meshes require surface equations. Use direct frequencies for volume media")
        policy = inspect(freq,blocks,materials,root,cancel)
        if policy is not None and not policy.active and progress:
            progress(f"{policy.reason}. Solving all frequencies directly.")
    elif len(freq)>1:
        from .materials import prepare_tables
        blocks,materials = prepare_tables(freq,blocks,materials,root,cancel)
    if volume:
        if opts.algorithm=='loop_tree':
            raise ValueError("The loop and tree basis requires a supported surface equation. Omit it for volume media")
        if opts.algorithm=='dihedral':
            raise ValueError("Dihedral reduction requires the triangle surface solver")
        if opts.tip_refine or opts.geometry_tolerance is not None:
            name = 'tip_refine' if opts.tip_refine else 'geometry_tolerance'
            raise ValueError(f"{name} is available only for the triangle surface solver")
        if opts.factor_tolerance is not None:
            raise ValueError("factor_tolerance requires a compressed surface solve")
        if opts.bevel_ratio is not None:
            raise ValueError("Automatic bevels require homogeneous surface layers. Draw explicit volume interfaces")
        if opts.air_reference:
            raise ValueError("air_reference applies only to homogeneous transmission surfaces")
        if opts.smooth_rings or opts.mirror_rings:
            name = 'mirror_rings' if opts.mirror_rings else 'smooth_rings'
            raise ValueError(f"{name} is available only for the surface solver")
        if opts.chief_points:
            raise ValueError("CHIEF requires a closed PEC or opaque impedance skin")
        from .illumination import ImageMismatch
        def integrate(settings):
            return solve_volume(t,labels,names,blocks,materials or {},root,settings,freq,az,el,transmitter,
                                plan,progress,cancel,min(initial_limit,_memory_budget(settings)),_compare,
                                sweep=sweep,checkpoints=checkpoints,allow_prediction=resume_dir is None)
        try:
            result = integrate(opts)
        except ImageMismatch as exc:
            # A skipped check anywhere in the sweep could be affected.
            # Leave the except block before reallocating the volume grid.
            if not opts.volume_images or resume_dir is not None or plan:
                raise
            warning = str(exc)+". Repeating every frequency with direct residual checks"
        else:
            return include_grids(result)
        if progress:
            progress(warning)
        result = integrate(replace(opts,volume_images=False))
        for item in result.diagnostics:
            item['alerts'].append(warning)
            item['volume_image_retry'] = True
        return include_grids(result)
    from .alignment import align
    if isinstance(blocks,dict) and spatial(blocks.values()):
        opts = replace(opts,align=False)
    world = t
    t,local = align(t,opts)
    scene = None
    # No cache crosses a solve call. Bulk tables can create or remove
    # an interface where two media coincide. Rebuild such scenes.
    dispersive = sampled_layer or any(isinstance(v,dict) and 'table' in v for v in (materials or {}).values())
    # A material window can certify that no requested sample removes
    # an interface. Continue to rebuild the laws on a reused geometry.
    tables = policy is not None and bool(policy.tables)
    fixed = not dispersive or (policy is not None and policy.active)
    mesh_caches = [{},{}] if len(freq)>1 and fixed else [None,None]
    r, pol = frame(np.repeat(az, len(el)), np.tile(el, len(az)))
    tx_frame = frame(*transmitter) if transmitter is not None else None
    data = None if plan else np.empty(shape, complex)
    diagnostics = [] if plan else [None]*len(freq)
    order = range(len(freq))
    sizing = eligible = None
    enabled = policy is None or policy.active
    if enabled and (opts.band_mesh or (opts.band_mesh is None and opts.frequency_tolerance is not None)):
        from .frequency import mesh_plan
        sizing,eligible = mesh_plan(freq,world,cancel,policy)
    if enabled and not plan and opts.frequency_tolerance is not None:
        from .frequency import schedule
        order = schedule(freq,data,diagnostics,world,r,tx_frame,opts.frequency_tolerance,cancel,progress,policy)
    if not plan:
        radius = .5*float(np.linalg.norm(np.ptp(world.reshape(-1,3),axis=0)))
    # Bind the observation frame on the first frequency that isn't restored.
    # A bare metal union can change the working axes of the input mesh.
    pending_alignment = True
    if not opts.align or materials or tables:
        world = None
    changes = np.zeros(shape,np.float32) if not plan and (opts.verify or opts.strict) else None
    difference = np.zeros_like(data) if changes is not None else None
    for i in order:
        ghz = freq[i]
        check(cancel)
        if checkpoints is not None:
            restored = checkpoints.read(i)
            if restored is not None:
                diagnostics[i] = restored[0]
                for grid,part in zip((data,changes,difference),restored[1:]):
                    if (grid is None)!=(part is None):
                        raise ValueError("Checkpoint and sweep verification settings differ")
                    if grid is not None:
                        grid[:,:,i:i+1] = part
                del part,restored
                continue
        if scene is None or dispersive or tables:
            specs,props = policy.at(ghz,blocks,materials) if tables else (blocks,materials or {})
            scene = _model(t, labels, names, specs, props, root, opts, cancel, ghz)
        if pending_alignment:
            pending_alignment = False
            if (world is not None and scene is not None and scene.kind=='pec' and scene.mesh.joined
                    and (specs is None or all(s=={'minus':'pec','plus':'air'} for s in specs.values()))):
                # The buried triangles and their order should not decide the
                # surface discretization. Recover the exterior from the
                # original coordinates to avoid a rounded round trip.
                exterior = prepare_pec(world,labels,weld=opts.weld_m,cancel=cancel)
                t,local = align(exterior.triangles,opts)
                labels = np.zeros(len(t),int)
                scene = _model(t,labels,names,specs,props,root,opts,cancel,ghz)
                scene.mesh.joined = True
                if np.ptp(exterior.block):
                    exterior.notes.append("Removed artificial block seams on the joined bare PEC exterior")
                scene.mesh.notes[:0] = exterior.notes+["Working frame from the joined bare PEC exterior"]
                del exterior
            world = None
            if local is not None:
                distance = (r+(r if tx_frame is None else tx_frame[0]))@local.origin
                r,pol = local.apply(r,pol)
                if tx_frame is not None:
                    tx_frame = local.apply(*tx_frame)
        if opts.ring_extrapolate and (scene is None or scene.kind!='pec' or scene.profile is None):
            raise ValueError("ring_extrapolate needs a closed PEC surface with recognized circular rings")
        if scene is None:
            if opts.smooth_check:
                raise ValueError("smooth_check needs a nonempty scattering boundary")
            if opts.chief_points:
                raise ValueError("CHIEF needs a scattering boundary")
            empty = dict(ghz=float(ghz), dof=0, estimated_bytes=sweep, sweep_bytes=sweep,
                         budget_bytes=initial_limit, estimated_seconds=0.,
                         notes=["All interfaces vanish in air"], alerts=[])
            if plan:
                diagnostics.append(empty)
            else:
                diagnostics[i] = empty
                data[:, :, i] = 0.
                if checkpoints is not None:
                    checkpoints.save(i,empty,data,changes,difference)
            continue
        looks = len(r) if transmitter is not None or opts.chief_points else len(
            fold_looks(scene.symmetry, 0., r, pol)[0])
        runs = [opts]
        if opts.ring_extrapolate:
            runs.append(replace(opts,quality='fine'))
        elif opts.verify or opts.strict:
            spacing, grade, minimum = opts.settings()
            runs.append(replace(opts, spacing=max(.01, spacing*.77), minimum=min(300000, int(minimum*1.6)),
                                grading=max(.15, grade*.9), quality='fine',
                                prism_intervals=2*opts.prism_intervals if opts.prism_intervals else None))
        fields = []
        records = []
        pending = []
        paired = len(runs)==2
        for choice,cache in zip(runs,mesh_caches):
            rim_scan = None
            if records and 'reactive_minimum' in records[0]:
                choice = replace(choice,minimum=int(1.6*records[0]['reactive_minimum']))
            if records and 'fin_refinement' in records[0]:
                rim_scan = records[0]['target_m']
                # Preserve the first grid's sizing policy. The second grid has
                # explicit overrides even when the first used automatic sizes.
                finer = choice.spacing if opts.spacing is not None else min(.16*.77,choice.spacing)
                choice = replace(choice,fin_refine=True,spacing=finer)
            joint = eligible is not None and eligible[i]
            prepare = partial(_one_grid,scene,ghz,looks,choice,cache,az,el,local,r,pol,tx_frame,
                              min(initial_limit,_memory_budget(opts)),plan,progress,cancel,rim_scan,
                              sizing[i] if joint else None,joint=joint,
                              mesh_index=policy.index if joint and policy is not None else None,
                              previous=records[0] if records else None,sweep=sweep)
            value,info,k = prepare(defer=paired)
            records.append(info)
            if paired:
                pending.append((value,choice))
                del value
            elif not plan:
                fields.append(value)
        if paired:
            from .forecast import retain_next
            # The last prepare call can rebuild the fine grid. The normal
            # path performs the mesh and operator setup once per grid.
            if not retain_next(records[0],pending[1][0],progress):
                pending.pop()
            if not plan:
                while pending:
                    check(cancel)
                    ready,choice = pending.pop(0)
                    fields.append(_run(ready,r,pol,tx_frame,choice,cancel,progress))
                    del ready
                if len(fields)==1:
                    check(cancel)
                    value,info,k = prepare()
                    records[-1] = info
                    fields.append(value)
            pending.clear()
        del prepare
        if local is not None:
            for info in records:
                local.describe(info)
            if fields:
                propagation = np.exp(1j*k*distance)[:,None]
                for value in fields:
                    value *= propagation
                del propagation
        if plan:
            if opts.ring_extrapolate:
                info['notes'].append("Planned standard and fine runs for second-order ring extrapolation")
            if enabled and opts.frequency_tolerance is not None:
                info['notes'].append("Budgeted a full solve. Frequency interpolation is tested at run time")
            diagnostics.extend(records)
            continue
        info = records[-1]
        if len(fields)==2:
            info['coarser'] = records[0]
            delta = _compare(fields[-1],fields[0],info,out=difference[:,:,i],
                             axes=(az,el),progress=progress,electrical_radius=k*radius,
                             monostatic=transmitter is None,cancel=cancel)
            changes[:,:,i] = delta.reshape(len(az),len(el),4)
        else:
            info['notes'].append("Single discretization. Accuracy against truth is unverified")
        if tx_frame is not None and 'air_reference' in info:
            from .transparent import check_polarization
            check_polarization(scene,r,pol,tx_frame,fields[-1],info,cancel)
        record_motion(fields[-1],fields[0] if paired else None,info,(az,el),
                      k*radius,transmitter is None,cancel)
        if opts.smooth_check:
            from .smooth import summarize
            summarize(info,(az,el))
        if opts.ring_extrapolate:
            from .refinement import project_rings
            project_rings(fields[-1],fields[0],info,cancel)
        if opts.strict and info['alerts']:
            raise ValueError("Strict verification failed. "+' '.join(info['alerts']))
        if progress:
            for message in info['alerts'][info.get('preflight_alert_count',0):]:
                progress(f"Warning at {ghz:g} GHz. {message}")
        diagnostics[i] = info
        data[:, :, i] = fields[-1].reshape(len(az), len(el), 4)
        if checkpoints is not None:
            checkpoints.save(i,info,data,changes,difference)
    if checkpoints is not None:
        checkpoints.check()
    if policy is not None:
        for row in diagnostics:
            row['frequency_policy'] = policy.describe()
    if dispersive and opts.air_reference is None:
        active = [d for d in diagnostics if d['dof']>0]
        if len({'air_reference' in d for d in active})>1:
            message = ("The transparent reference changes across the material sweep. "
                       "Set air_reference=true on pure transmission problems to keep the same "
                       "equation and check for artificial steps")
            for d in active:
                d['alerts'].append(message)
            if opts.strict and not plan:
                raise ValueError("Strict verification failed. "+message)
            if progress:
                progress("Warning. "+message)
    check(cancel)
    if not plan and progress and changes is None and any(d['dof'] for d in diagnostics):
        how = "Omit frequency_tolerance and use" if opts.frequency_tolerance is not None else "Use"
        progress(f"Single grid. Discretization error is unknown. {how} --verify to check every requested look")
    result = diagnostics if plan else Result(az, el, freq, data, diagnostics, transmitter, changes, difference)
    return include_grids(result)
