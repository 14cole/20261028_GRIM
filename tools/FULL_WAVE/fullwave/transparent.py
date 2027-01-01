"""Remove the discretization leakage of a transparent transmission problem.

Keep the same oriented patches and current maps as in the material run.
Equal material names must NOT be collapsed in the auxiliary operator.
The zero-contrast run has no wall, metal, or free current sheet.
"""
from __future__ import annotations

from copy import copy
from dataclasses import replace
from time import perf_counter

import numpy as np

from .assembly import Operator
from .regions import RegionalOperator, sides
from .topology import check


THRESHOLD = .1


def plan(scene,options):
    """Decide on the actual reduced media present at this physical frequency."""
    enabled = options.air_reference
    if enabled is False:
        return None
    bare = scene.kind=='region' and all(set(s)=={'minus','plus'} for s in scene.boundaries)
    names = {v for pair in sides(scene.boundaries) for v in pair} if bare else set()
    if not names or 'pec' in names or 'air' not in names:
        if enabled:
            raise ValueError("air_reference needs only homogeneous transmission interfaces, "
                             "without metal, impedance or sheets")
        return None
    laws = [scene.materials[name] for name in names if name!='air']
    if not laws:
        return None
    contrast = [abs(e-1)+abs(m-1) for e,m in laws]
    if enabled is None and max(contrast)>=THRESHOLD:
        return None
    if options.algorithm not in ('dense','auto','cyclic','dihedral','loop_tree') or options.precision=='mixed':
        raise ValueError("Resolving weak transmission with air_reference needs dense, cyclic or loop and tree "
                         "double-precision factors. Use auto, or select volume_cells for a volume check")
    return dict(automatic=enabled is None,regions=len(laws),minimum_contrast=float(min(contrast)),
                maximum_contrast=float(max(contrast)),
                minimum_imbalance=float(min(abs(e-m)/max(abs(e-1)+abs(m-1),1.e-300)
                                            for e,m in laws)))


def polarization_nulls(laws,r,pol,tx,field,cancel):
    """First-order material factor only, independent of phase and geometry.

    For any scalar region the Born amplitude is a scalar Fourier
    integral times the same electric/magnetic polarization factor.
    Requiring that factor to vanish in *every* region is sufficient.
    It need not detect cancellation between different spatial regions.
    """
    directions,source = tx
    electric = source[0].T
    magnetic = np.cross(source[0],directions[0]).T
    contrasts = [(e-1,m-1) for e,m in laws if e!=1 or m!=1]
    peak = float(abs(field).max())
    scale = 1.e-12
    count = visible = 0
    largest = -1.
    worst = None
    for begin in range(0,len(r),2048):
        check(cancel)
        part = slice(begin,begin+2048)
        q = pol[part]
        a = q@electric
        b = np.cross(q,r[part,None])@magnetic
        dark = np.ones(a.shape,dtype=bool)
        for e,m in contrasts:
            check(cancel)
            dark &= abs(e*a-m*b)<=scale*(abs(e)+abs(m))
            if not dark.any():
                break
        # Match the archive order VV, HH, VH, HV.
        dark = dark[:,[0,1,0,1],[0,1,1,0]]
        value = np.where(dark,abs(field[part]),-1.)
        count += int(dark.sum())
        visible += int((value>scale*peak).sum())
        if value.max()>largest:
            i,j = np.unravel_index(value.argmax(),value.shape)
            largest = float(value[i,j])
            worst = dict(look_index=begin+int(i),channel=('VV','HH','VH','HV')[j],field_m=largest)
    return dict(total=count,above_numerical_floor=visible,relative_floor=scale,largest=worst)


def check_polarization(scene,r,pol,tx,field,info,cancel):
    """Alert if a weak transmission field relies on higher-order scattering."""
    record = info['air_reference']
    if record['maximum_contrast']>=THRESHOLD:
        return
    names = sorted({v for pair in sides(scene.boundaries) for v in pair}-{'air'})
    laws = [scene.materials[name] for name in names]
    state = polarization_nulls(laws,r,pol,tx,field,cancel)
    record['first_order_nulls'] = state
    n = state['above_numerical_floor']
    if n:
        worst = state['largest']
        info['alerts'].append(f"First-order scattering vanishes in every material for {n} "
            f"nonzero bistatic samples. Largest at look index {worst['look_index']} "
            f"{worst['channel']}. Higher-order scattering and numerical leakage can be "
            "hard to separate. Cross-check with volume_cells")


class DoubledAir(RegionalOperator):
    """For a single material, the two maps have opposite signs on every trace."""
    def submatrix(self,*args,**kw):
        result = self.ops[0].submatrix(*args,**kw)
        result *= 2.
        return result


def empty_operator(p,options):
    original = p.operator.ops
    assert p.operator.load is None
    # Share the quadrature and geometry but keep diagnostic counters separate.
    air = copy(original[0])
    air.near_stats = np.zeros_like(air.near_stats)
    if len(original)==2:
        return DoubledAir([air])
    # A material junction needs the original incidence of every region.
    # Simply doubling the air block would leave the buried traces singular.
    ops = [air]
    for op in original[1:]:
        new = Operator(p.mesh,op.map,p.k,high=options.quality=='fine',both=True)
        if options.near_tolerance is not None:
            new.control_near(options.near_tolerance)
        ops.append(new)
    return RegionalOperator(ops)


def solve_pair(p,r,pol,transmitter,options,cancel,progress,run):
    """Use two serial solves. Only the far field and optional power currents persist."""
    tic = perf_counter()
    meta = p.diagnostics
    d = meta['air_reference']
    opts = replace(options,precision='double',compress_rhs=False,
                   angular_interpolation=False if p.modes is not None else options.angular_interpolation)
    if progress:
        progress("Solving the identical current basis with air on both sides.")
    info = dict(estimated_seconds=meta['estimated_seconds']*.5,hierarchy=None,alerts=[],notes=[])
    if 'dihedral' in meta:
        info['dihedral'] = d['reference_dihedral'] = {}
    if 'axis_cycle' in meta:
        info['axis_cycle'] = dict(meta['axis_cycle'])
    if 'loop_tree' in meta:
        info['loop_tree'] = d['reference_loop_tree'] = dict(meta['loop_tree'])
    companion = replace(p,operator=empty_operator(p,opts),probe_count=0,
                        diagnostics=info,alerts=info['alerts'])
    reference = {}
    reference['field'] = run(companion,r,pol,transmitter,opts,cancel,progress,capture=reference)
    del companion
    check(cancel)
    if progress:
        progress("Solving the material problem and removing the transparent field.")
    actual = run(p,r,pol,transmitter,opts,cancel,progress,subtract=reference)
    removed = float(np.max(abs(reference['field'])))
    result = float(np.max(abs(actual)))
    ratio = removed/max(result,1.e-100)
    d.update(reference_peak_m=removed,corrected_peak_m=result,reference_over_peak=ratio,
             reference_residual=info['relative_residual'],material_residual=meta['relative_residual'],
             reference_seconds=info['seconds'],material_seconds=meta['seconds'],
             reference_columns=info['columns'],material_columns=meta['columns'])
    if info.get('near_integrals'):
        d['reference_near_integrals'] = info['near_integrals']
    for msg in info['alerts']:
        if msg not in p.alerts:
            p.alerts.append("Transparent solve. "+msg)
    for key in ('relative_residual','incident_error'):
        meta[key] = max(meta[key],info[key])
    meta['pivot_ratio'] = min(meta['pivot_ratio'],info['pivot_ratio'])
    for key in ('columns','nonzero_columns','corrections','fallbacks'):
        meta[key] += info[key]
    for stage,elapsed in info['times'].items():
        meta['times'][stage] = meta['times'].get(stage,0.)+elapsed
    meta['factors'] = info['factors']+meta['factors']
    if ratio>.1:
        p.alerts.append("The transparent discretization radiated over 10% of the corrected "
                        "peak. Verify the corrected field and compare with a volume calculation")
    meta['seconds'] = perf_counter()-tic
    return actual
