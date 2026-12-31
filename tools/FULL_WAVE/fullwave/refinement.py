"""Magnitude and coherent change on the same directional grid."""
from __future__ import annotations

from dataclasses import dataclass
import numpy as np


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


def compare(f,other,info,*,out=None):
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
        info['alerts'].append(f"{int(uncertain.sum())} samples differ by over 1 dB under refinement")
    if (visible & weak).any():
        info['alerts'].append(f"{int((visible & weak).sum())} weak samples between 40 and 80 dB "
                              "below peak differ by over 3 dB under refinement")
    if info['check_complex_peak']>.05:
        info['alerts'].append("Complex field changed by more than 5% of peak under refinement")
    if extra.any():
        info['alerts'].append(f"{int(extra.sum())} additional samples passed the magnitude check "
                              "but changed in phase enough to exceed the local complex tolerance")
    coarse = info.get('coarser')
    if coarse is not None and 'target_m' in info and 'dof' in coarse and info['dof']<=coarse['dof']:
        info['alerts'].append("Refinement did not increase the current count. Check mesh resolution")
    return change
