"""Compare the optional power observer to a separate full bistatic field sweep."""
from argparse import ArgumentParser
from time import perf_counter,process_time

import numpy as np
from fullwave import solve
from orchestration.checks.full_wave.bodies import C0,looks_of
from .balance import subject
from .metrics import report


def matrix(value):
    m = np.diag(value['diagonal']).astype(complex)
    m[0,1] = complex(*value['cross'])
    m[1,0] = m[0,1].conjugate()
    return m


def full_grid(obj,model,ghz,source,axes,opt,order):
    """Integrate a differently rotated, higher-order grid from the public API."""
    a,e = np.degrees(np.arctan2(source[1],source[0])),np.degrees(np.arcsin(np.clip(source[2],-1.,1.)))
    phi = (np.arange(2*order)*180/order+13.7)%360
    az = np.r_[phi,a+180.]
    z,w = np.polynomial.legendre.leggauss(order)
    el = np.r_[np.degrees(np.arcsin(z)),-e]
    # Reuse a matching grid location instead of asking for a duplicate.
    aa,ia = np.unique(az,return_inverse=True)
    ee,ie = np.unique(el,return_inverse=True)
    sol = solve(obj,[ghz],aa,ee,transmitter=(a,e),options=dict(opt,angular_interpolation=False),
                progress=None,**model)
    f = sol.field[ia.ravel()[:,None],ie.ravel()[None,:],0]
    field = f[:,:,[0,2,3,1]].reshape(len(az),len(el),2,2)
    # Test four independent transmit states by summing intensities.
    # Recover the complex off-diagonal entry using polarization identities.
    _,v,h = looks_of(np.array([a]),np.array([e]))
    turn = np.vstack([v,h])@np.asarray(axes).T
    energy = []
    extinction = []
    for weight in ([1.,0.],[0.,1.],[1.,1.],[1.,1.j]):
        q = turn@np.array(weight)
        b = field@q
        density = (abs(b[:-1,:-1])**2).sum(2)
        energy.append(np.pi/order*np.sum(density@w))
        extinction.append(-2*C0/(1.e9*ghz)*np.vdot(q,b[-1,-1]*[1.,-1.]).imag)
    def recover(entries):
        u,v,plus,circular = entries
        off = .5*((plus-u-v)-1j*(circular-u-v))
        return np.array([[u,off],[off.conjugate(),v]])
    return recover(extinction),recover(energy),sol.diagnostics[0]


CASES = dict(
    solid=('solid',dict()),
    loaded=('loaded',dict()),
    pec=('sphere',dict()),
    mirror=('can',dict(algorithm='dense')),
    cyclic=('can',dict(algorithm='cyclic')),
    layer=('layer',dict()),
    film=('film_loss',dict()),
    resistive=('resistive',dict()),
    tensor=('tensor',dict(volume_cells=8)),
    coupled=('coupled',dict(volume_cells=6)),
    chief=('sphere',dict(share=0.,chief_points=3,algorithm='symmetric',leaf_size=128)),
    axial=('can',dict(algorithm='axial',leaf_size=128)),
    symmetric=('loaded',dict(algorithm='symmetric',leaf_size=128)),
)


def run(name,minimum=480,ghz=.69,order=15,threads=1,fixed=False):
    target,extra = CASES[name]
    obj,model,dissipative = subject(target)
    law = 'passive' if dissipative else 'lossless'
    opt = dict(minimum=minimum,threads=threads,**extra)
    kw = dict(options=dict(opt,power_check=law),progress=None)
    if fixed:
        kw['transmitter'] = (29.,16.)
    meta = dict(name=name,options=opt,law=law,fixed=fixed,order=order,ghz=ghz)
    start,cpu = perf_counter(),process_time()
    try:
        out = solve(obj,[ghz],[-13.,27.],[17.],**kw,**model)
        wall,work = perf_counter()-start,process_time()-cpu
        details = out.diagnostics[0]
        power = details['power_check']
        start_ref,cpu_ref = perf_counter(),process_time()
        ext,rad,d = full_grid(obj,model,ghz,power['direction'],power['basis'],opt,order)
        ref_wall,ref_work = perf_counter()-start_ref,process_time()-cpu_ref
    except ValueError as exc:
        report('refused',start,**meta,reason=str(exc))
        return
    ediff = float(np.linalg.norm(ext-matrix(power['extinction_m2']),ord=2)/power['scale_m2'])
    sdiff = float(np.linalg.norm(rad-matrix(power['scattered_m2']),ord=2)/power['scale_m2'])
    report('power',start,**meta,wall_s=wall,cpu_s=work,reference_s=ref_wall,
           ref_cpu_s=ref_work,dof=details['dof'],algorithm=details.get('algorithm',details.get('method')),
           power=power,plan=details['power_plan'],alerts=details['alerts'],residual=details['relative_residual'],
           reference_residual=d['relative_residual'],extinction_error=ediff,radiation_error=sdiff)
    return ediff,sdiff,power


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('name',choices=CASES)
    p.add_argument('--minimum',type=int,default=480)
    p.add_argument('--ghz',type=float,default=.69)
    p.add_argument('--threads',type=int,default=1)
    p.add_argument('--order',type=int,default=15)
    p.add_argument('--fixed',action='store_true')
    run(**vars(p.parse_args()))
