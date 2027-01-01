"""Magnitude and coherent change on the same directional grid."""
from __future__ import annotations

from dataclasses import dataclass
import hashlib
import numpy as np

from .topology import check


# Shrinking one amplitude by L dB changes its complex value by this
# fraction of the larger amplitude, even when the phase is identical.
MAIN = 1. - 10.**(-1./20.)
WEAK = 1. - 10.**(-3./20.)

# The user can deliberately trade spatial resolution for survey speed.
# Keep the warning even when the band interpolant of that same mesh is accurate.
COARSE_TARGET = ("Custom bulk edge target is coarser than survey. Weak returns can be "
                 "wrong by tens of dB even with good power balance. Check standard and finer meshes")
THIN_WALL = ("Thin wall beside a coarse ungraded crease. Weak returns can move by more than 3 dB. "
             "Try fin_refine=true and compare a finer mesh")


def surface_resolution(mesh,cancel=None):
    """Actual panel scale and identity of this ordered, labeled surface mesh.

    Weight the square of the longest side by physical area. This avoids
    counting a profusion of tiny rim triangles as better bulk resolution.
    The digest recognizes literal repeats, regardless of integration rule.
    """
    digest = hashlib.sha256()
    area = total = 0.
    for start in range(0,len(mesh.faces),8192):
        check(cancel)
        sl = slice(start,start+8192)
        t = np.ascontiguousarray(mesh.points[mesh.faces[sl]],dtype='<f8')
        digest.update(t)
        digest.update(np.ascontiguousarray(mesh.block[sl],dtype='<i8'))
        u,v = t[:,1]-t[:,0],t[:,2]-t[:,0]
        twice = np.linalg.norm(np.cross(u,v),axis=1)
        side2 = np.maximum.reduce([np.einsum('ij,ij->i',s,s) for s in (u,v,u-v)])
        area += float(twice.sum())
        total += float(twice@side2)
    if not area>0. or not np.isfinite(total) or total<=0:
        raise ValueError("Surface verification needs finite panels with positive area")
    return dict(panels=len(mesh.faces),area_m2=area*.5,rms_longest_m=float(np.sqrt(total/area)),
                ordered_sha256=digest.hexdigest())


def compare_surfaces(coarse,fine):
    """Warn about repeated grids before relying on any field comparison."""
    a,b = coarse['surface_resolution'],fine['surface_resolution']
    same = a['ordered_sha256']==b['ordered_sha256']
    count = b['panels']/a['panels']
    length = b['rms_longest_m']/a['rms_longest_m']
    target = fine['target_m']/coarse['target_m']
    fine['mesh_comparison'] = dict(identical=same,panel_ratio=count,edge_ratio=length,
                                   target_ratio=target)
    if same:
        issue = "Verification repeated the same surface mesh"
    elif target>=1.-1.e-12:
        issue = "Verification did not shorten the requested bulk edge length"
    elif count<=1.:
        issue = "Verification did not increase the number of surface panels"
    elif fine['dof']<=coarse['dof']:
        issue = "Verification did not increase the current count"
    elif length>=1.-1.e-12:
        issue = "Verification did not reduce the area-weighted edge length"
    else:
        return
    fine['alerts'].append(issue+". Agreement can conceal discretization error. "
                          "Check the mesh limits and compare a separately resolved surface")


@dataclass
class Changes:
    peak: float
    db: np.ndarray
    delta: np.ndarray
    relative: np.ndarray
    stronger: np.ndarray
    main: np.ndarray


def compare_samples(f,other,*,reference=False):
    """Compare two arrays of complex amplitudes at one frequency.

    During refinement use the fine peak and count samples above the
    floor on either mesh. For an external control use the second
    operand alone to establish both the peak and the sample classes.
    """
    f,other = np.asarray(f,dtype=complex),np.asarray(other,dtype=complex)
    if f.shape!=other.shape or not f.size:
        raise ValueError("The two results need the same nonempty grid")
    if not np.isfinite(f).all() or not np.isfinite(other).all():
        raise ValueError("Cannot compare nonfinite fields")
    a,b = abs(f),abs(other)
    peak = float(np.max(b if reference else a))
    if not peak:
        peak = float(np.max(a if reference else b)) or 1.
    tiny = max(peak*1.e-15,np.nextafter(0.,1.))
    # Both amplitudes are nonnegative. Subtract logs to avoid overflow
    # if the two solutions differ by an extreme scale factor.
    db = 20.*(np.log10(np.maximum(a,tiny))-np.log10(np.maximum(b,tiny)))
    stronger = np.maximum(a,b)
    main = (b if reference else stronger)>=peak*.01
    delta = f-other
    relative = abs(delta)/np.maximum(stronger,tiny)
    return Changes(peak,db,delta,relative,stronger,main)


def phase(f,other,peak):
    """Signed difference in degrees, with NaN for numerically undefined phase."""
    angle = np.angle(f)-np.angle(other)
    angle = np.degrees(np.arctan2(np.sin(angle),np.cos(angle)))
    return np.where(np.minimum(abs(f),abs(other))>1.e-15*peak,angle,np.nan)


def _locations(sample,f,other,diff,visible,extra,axes,info,progress):
    """Name the largest changes in input coordinates, including near nulls."""
    az,el = axes
    if f.size!=len(az)*len(el)*4:
        raise ValueError("Verification needs four channels for each requested direction")
    locations = info['check_worst'] = {}
    prefix = f"{info['ghz']:g} GHz grid change, fine minus coarse"
    for key,label,mask,value in (
            ('main','through -40 dB',sample.main,diff),
            ('weak','-40 to -80 dB',visible,diff),
            ('deep','below -80 dB',~(sample.main|visible),diff),
            ('phase','extra complex flags',extra,sample.relative)):
        if not mask.any():
            continue
        idx = int(np.where(mask,value,-1.).argmax())
        direction,ch = divmod(idx,4)
        i,j = divmod(direction,len(el))
        signed = float(sample.db.flat[idx])
        delta = float(abs(sample.delta.flat[idx]))
        angle = float(phase(f.flat[idx],other.flat[idx],sample.peak))
        name = ('VV','HH','VH','HV')[ch]
        locations[key] = dict(azimuth_deg=float(az[i]),elevation_deg=float(el[j]),channel=name,
                              signed_dB=signed,absolute_error_m=delta,
                              relative_to_larger=float(sample.relative.flat[idx]),
                              phase_deg=angle if np.isfinite(angle) else None)
        if progress and (key=='main' or key=='phase' or abs(signed)>3.):
            rotation = '' if key!='phase' else f", phase {angle:+.4g} deg"
            progress(f"{prefix} {label}. {name} at az {az[i]:g}, el {el[j]:g} deg "
                     f"changed {signed:+.5g} dB{rotation} (complex difference {delta:.4g} m)")


def angular_change(sample,f,axes,electrical_radius,monostatic,cancel=None):
    """Return point flags, additional flags and the local change in meters."""
    from .neighbors import nearby
    active = sample.stronger>=1.e-4*sample.peak
    large = abs(sample.db)>np.where(sample.main,1.,3.)
    point = active & (large | (sample.relative>np.where(sample.main,MAIN,WEAK)))
    bound = nearby(abs(sample.delta),*axes,electrical_radius,monostatic,cancel)
    extra = active & ~point & (bound>WEAK*abs(f))
    return point,extra,bound


def _nearby(sample,f,axes,info,electrical_radius,monostatic,cancel):
    from .neighbors import window
    point,extra,change = angular_change(sample,f,axes,electrical_radius,monostatic,cancel)
    count = int(extra.sum())
    d = info['check_angular'] = dict(electrical_radius=float(electrical_radius),
        monostatic=bool(monostatic),window_deg=window(electrical_radius,monostatic),
        point_count=int(point.sum()),extra_count=count,
        extra_weak_count=int((~sample.main & extra).sum()))
    if count:
        # A nonzero coarse field at a fine zero would already have a
        # point flag. Report the additional return most exposed to change.
        ratio = np.divide(change,abs(f),out=np.zeros_like(change),where=extra)
        pos = int(ratio.argmax())
        i,ch = divmod(pos,4)
        az,el = axes
        a,b = divmod(i,len(el))
        d['largest'] = dict(azimuth_deg=float(az[a]),elevation_deg=float(el[b]),
                            channel=('VV','HH','VH','HV')[ch],
                            local_change_m=float(change.flat[pos]),fine_m=float(abs(f.flat[pos])))
        who = 'sample is' if count==1 else 'samples are'
        info['alerts'].append(f"{count} additional {who} sensitive to mesh changes at nearby "
                              "angles. Check these small returns against an independent control")


def compare(f,other,info,*,out=None,axes=None,progress=None,electrical_radius=None,
            monostatic=True,cancel=None):
    """Report signed fine-minus-coarse changes. Keep even the weakest returns."""
    sample = compare_samples(f,other)
    peak,change,mask = sample.peak,sample.db,sample.main
    if np.any(f)!=np.any(other):
        info['alerts'].append("Only one discretization predicts a null")
    if out is not None:
        out[...] = sample.delta.reshape(out.shape)
    diff = abs(change)
    uncertain = mask & (diff>1.)
    weak = ~mask & (diff>3.)
    visible = ~mask & (sample.stronger>=1.e-4*peak)
    complex_main = mask & (sample.relative>MAIN)
    complex_weak = ~mask & (sample.relative>WEAK)
    extra = (complex_main & ~uncertain) | (visible & complex_weak & ~weak)
    if axes is not None:
        _locations(sample,f,other,diff,visible,extra,axes,info,progress)
        if electrical_radius is not None:
            _nearby(sample,f,axes,info,electrical_radius,monostatic,cancel)

    def examples(flag):
        # Full changes live in the archive. Avoid a large JSON copy.
        indices = np.flatnonzero(flag)[:128]
        return np.array(np.unravel_index(indices,f.shape)).T.tolist()
    info.update(check_max_db=float(diff[mask].max(initial=0.)),
                check_complex_peak=float(abs(sample.delta).max()/peak),
                check_weak_max_db=float(diff[~mask].max(initial=0.)),
                check_over_1db_count=int(uncertain.sum()),
                check_over_3db_count=int(np.count_nonzero(mask & (diff>3.))),
                check_weak_over_3db_count=int(weak.sum()),
                check_over_1db=examples(uncertain),
                check_over_3db=examples(mask & (diff>3.)),
                check_weak_over_3db=examples(weak),
                check_main_samples=int(mask.sum()),
                check_weak_samples=int((~mask).sum()),
                check_complex_local_max=float(sample.relative[mask].max(initial=0.)),
                check_complex_local_count=int(complex_main.sum()),
                check_complex_weak_count=int(complex_weak.sum()),
                check_phase_extra_count=int(extra.sum()),
                check_phase_extra=examples(extra))
    if uncertain.any():
        count = info['check_over_1db_count']
        who = "1 sample differs" if count==1 else f"{count} samples differ"
        info['alerts'].append(f"{who} by over 1 dB under refinement")
    if (visible & weak).any():
        count = int((visible & weak).sum())
        what,verb = ("sample","differs") if count==1 else ("samples","differ")
        info['alerts'].append(f"{count} weak {what} between 40 and 80 dB "
                              f"below peak {verb} by over 3 dB under refinement")
    if info['check_complex_peak']>.05:
        info['alerts'].append("Complex field changed by more than 5% of peak under refinement")
    if extra.any():
        count = info['check_phase_extra_count']
        what = "sample" if count==1 else "samples"
        info['alerts'].append(f"{count} additional {what} passed the magnitude check "
                              "but changed in phase enough to exceed the local complex tolerance")
    coarse = info.get('coarser')
    if ('mesh_comparison' not in info and coarse is not None and 'target_m' in info
            and 'dof' in coarse and info['dof']<=coarse['dof']):
        info['alerts'].append("Refinement did not increase the current count. Check mesh resolution")
    return change


def inherit_alerts(info):
    """Keep warnings from both fields whenever extrapolation uses both."""
    if info.get('extrapolation_scale',0.)>0.:
        for message in info['coarser'].get('alerts',[]):
            warning = "Coarse grid used for extrapolation. "+message
            if message not in info['alerts'] and warning not in info['alerts']:
                info['alerts'].append(warning)


def project_rings(fine,coarse,info,cancel=None):
    """Try a leading h² term on smooth PEC ring meshes. Keep both direct grids recoverable."""
    first = info['coarser']
    ratio = info['target_m']/first['target_m']
    test = info['ring_extrapolation'] = dict(target_ratio=ratio,order=2,applied=False)
    change = info['mesh_comparison']
    if (not 0.<ratio<1. or change['identical'] or change['panel_ratio']<=1. or
            change['edge_ratio']>=1. or first['dof']>=info['dof']):
        info['alerts'].append('Ring extrapolation rejected. The surface did not refine. Returning the fine grid')
        return
    factor = ratio**2/(1.-ratio**2)
    check(cancel)
    peak = float(abs(fine).max())
    increment = factor*(fine-coarse)
    amount = float(abs(increment).max())
    test.update(maximum_correction_m=amount,proposed_scale=factor)
    # No amplification beyond the size of a one-decibel change at peak.
    if not peak or not np.isfinite(amount) or amount>MAIN*peak:
        info['alerts'].append('Ring extrapolation rejected. Large correction or zero peak. Returning the fine grid')
        return
    predicted = fine+increment
    sample = compare_samples(predicted,fine,reference=True)
    active = sample.stronger>=1.e-4*sample.peak
    main = sample.main & (abs(sample.db)>1.)
    weak = ~sample.main & active & (abs(sample.db)>3.)
    test.update(applied=True,main_over_1db=int(main.sum()),weak_over_3db=int(weak.sum()),
                main_max_db=float(abs(sample.db[sample.main]).max(initial=0.)),
                weak_max_db=float(abs(sample.db[~sample.main]).max(initial=0.)))
    if main.any() or weak.any():
        info['alerts'].append('Ring extrapolation moved a main return by over 1 dB or a visible weak '
                              'return by over 3 dB. Inspect both direct grids')
    mismatch = abs(predicted[:,2]-predicted[:,3]).max()/abs(predicted).max()
    test['reciprocity_relative_peak'] = float(mismatch)
    if mismatch>.003:
        info['alerts'].append('Extrapolated cross-polar reciprocity mismatch exceeds 0.3% of peak')
    check(cancel)
    fine[:] = predicted
    info['extrapolation_scale'] = factor
    inherit_alerts(info)
    info['notes'].append('Applied experimental second-order extrapolation to smooth metal rings. '
                         'Refinement, mirror and power checks refer to the direct fields')


def motion_phase(info):
    """Sampled two-way path change and potential sag on a rotational mesh."""
    phase = max(2.*info.get('geometry_change',{}).get('max_rad',0.),
                info.get('rings',{}).get('mesh_phase_rad',0.))
    if not np.isfinite(phase) or phase<0.:
        raise ValueError("Invalid phase scale for the surface sensitivity test")
    return float(min(1.,phase))


def motion_values(field,info,axes,kR,monostatic,cancel=None):
    """Single-grid sensitivity to differential displacement near an angular null."""
    from .neighbors import nearby
    check(cancel)
    phase = motion_phase(info)
    if not phase:
        return np.zeros(field.shape,bool),np.zeros(field.shape,float)
    amplitude = abs(field)
    peak = amplitude.max()
    local = nearby(amplitude,*axes,kR,monostatic,cancel,width=2.*np.pi)
    local -= amplitude
    local *= phase
    return (local>WEAK*amplitude)&(amplitude>=peak*1.e-4),local


def record_motion(fine,coarse,info,axes,kR,monostatic,cancel=None):
    """Keep the geometric warning separate from the measured two-grid changes."""
    from .neighbors import window
    from .files import CHANNELS
    az,el = axes
    detail = dict(electrical_radius=float(kR),monostatic=monostatic,
                  window_deg=float(min(2.*np.pi*window(kR,monostatic),np.nextafter(180.,0.))))
    combined = np.zeros(fine.shape,bool)
    for name,field,row in (('final',fine,info),('coarse',coarse,info.get('coarser'))):
        if field is None:
            continue
        mask,scale = motion_values(field,row,axes,kR,monostatic,cancel)
        combined |= mask
        counts = detail[name] = dict(phase_rad=motion_phase(row),count=int(mask.sum()))
        if mask.any():
            pos = int(np.argmax(np.where(mask,scale,-1.)))
            i,j,k = np.unravel_index(pos,(len(az),len(el),4))
            counts['largest'] = dict(azimuth_deg=float(az[i]),elevation_deg=float(el[j]),
                                     channel=CHANNELS[k],amplitude_m=float(abs(field.flat[pos])),
                                     proxy_m=float(scale.flat[pos]))
        del mask,scale
    count = detail['count'] = int(combined.sum())
    info['geometry_sensitivity'] = detail
    if count:
        worst = max((detail[k]['largest'] for k in ('final','coarse')
                     if k in detail and detail[k]['count']),key=lambda x:x['proxy_m'])
        item = 'sample' if count==1 else 'samples'
        info['alerts'].append(f"Geometry sensitivity at {count} {item} near larger returns. "
                              f"Check {worst['channel']} at az {worst['azimuth_deg']:g}, "
                              f"el {worst['elevation_deg']:g} degrees and inspect fullwave.review --motion")
