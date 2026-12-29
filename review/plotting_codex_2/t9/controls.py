"""Direct-sum and mixed-step controls, including perturbing the repository test."""
import numpy as np
from methods import (C,current,grid,form_isar,direct,taper,alternative,phase,
                     complete,fast,rows)
from study import db, export
from scenes import scene
from GRIM_Backend.isar.backprojection import _window_at
from GRIM_Backend.isar.support import spacing_weights, _spacing_table


def check_weight(mode,a,f,h,native=True):
    """Re-evaluate the production quadrature with direct exponentials."""
    x,y,z = current(mode,a,f,h)
    measured = np.isfinite(h)
    if mode == 'ISAR':
        w = spacing_weights(a,f,measured)(slice(None))
    else:
        table, which = _spacing_table(f,measured)
        w = table[which]
    window = taper(mode,a,f)
    if native:
        window = _window_at(np.hanning,f)[None,:]
        if mode == "ISAR":
            window = _window_at(np.hanning,a)[:,None]*window
    w = w*measured*window
    ref = direct(mode,a,f,np.nan_to_num(h),x,y,w)
    # Complete jittered rows use GRIM's separate sinc interpolation branch.
    if mode == "range":
        ref[measured.all(axis=1)] = np.nan
    bright = ref > .01
    errors = np.where(bright,abs(20*np.log10(z/ref)),np.nan)
    i,j = np.unravel_index(np.nanargmax(errors),z.shape)
    return dict(mode=mode,taper="GRIM" if native else "physical_Hann",
                max_dB_error=errors[i,j], x_m_or_az_deg=x[i], y_m=y[j], actual_dB=db(z[i,j]),
                expected_dB=db(ref[i,j]), count_over_0p1=int(np.sum(errors>.1)),
                count_over_1=int(np.sum(errors>1)), pixels=int(bright.sum()),
                max_amplitude_error=np.nanmax(abs(z-ref)),
                positive_look_share=w[a>0].sum()/w.sum() if mode=='ISAR' else '')


def perturbed():
    # After the independent benchmark, repeat MixedSteps.test_in_a_joined_file...
    # with additional independent holes. Use that test's own exclusion box.
    a = np.linspace(-8,8,161)
    left = 9e9+1e7*np.arange(201)
    for step in [7,20]:
        right = 9e9+step*1e6*np.arange(2000//step+1)
        f = np.union1d(left,right)
        for seed in [-1,0,1]:
            valid = np.where(a[:,None]<0,np.isin(f,left),np.isin(f,right))
            if seed >= 0:
                valid &= np.random.default_rng(seed).random(valid.shape)>.03
            h = np.where(valid,phase(a,f,[(.35,.5,1.)]),np.nan)
            band = form_isar(grid(a,f,h),reconstruction='backprojection',aperture_mode='coherent')[0][0]
            x,y,z = band['x_range'],band['y_range'],band['magnitude']
            from GRIM_Backend.isar.geometry import blank_unsupported
            shown = np.isfinite(blank_unsupported(band, z.copy()))
            far = (abs(x[:,None]-.35)>=.45)|(abs(y-.5)>=.35)
            # Both coordinates must be in the unambiguous interval for every projected look.
            safe = np.ones(far.shape,bool)
            for theta in np.radians(a):
                safe &= abs(x[:,None]*np.sin(theta)+y*np.cos(theta)) <= C/(4*max(step,10)*1e6)
                safe &= abs(x[:,None]*np.cos(theta)-y*np.sin(theta)) <= C/(4*11e9*np.radians(.1))
            for method in ['GRIM','rows','LS']:
                if method == "GRIM":
                    v = z
                elif method == "LS":
                    at,ft,pred = complete('ISAR',a,f,h,P=1.,X=1.)
                    v = fast('ISAR',at,ft,pred,x,y,taper('ISAR',at,ft))
                else:
                    v = alternative(method,'ISAR',a,f,h,x,y)
                i,j = np.unravel_index(np.argmax(np.where(far,v,-1)),v.shape)
                yield dict(other_MHz=step, seed=seed, method=method,
                           y_extent_m=abs(y).max(), outside_dB=db(v[i,j]), x_m=x[i], y_m=y[j],
                           visible=int(shown[i,j]), inside_common_support=int(safe[i,j]), safe_outside_dB=db(v[far&safe].max()),
                           true_dB=db(v[~far].max()))


def controls():
    checks=[]
    for mode in ['ISAR','range']:
        for seed in [0,1,15]:
            a,f,h = scene(mode,'missing',seed)
            for native in (True,False):
                checks.append(dict(seed=seed,**check_weight(mode,a,f,h,native)))
    a,f,h=scene("ISAR","complete")
    checks.append(dict(seed=-1,**check_weight('ISAR',a,f,h)))
    export('direct.csv',checks)
    export('replication.csv',list(perturbed()))


if __name__ == '__main__':
    controls()
