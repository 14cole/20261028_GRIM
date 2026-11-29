"""Check off-boundary Green identities and conservation of energy from returned traces."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np
from numpy.polynomial.legendre import leggauss, legvander
from scipy.special import hankel2

study = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(study / 'nystrom'))
from coated import solve

def resample(mesh, u, dn, quadrature_order):
    """Integrate interpolated physical traces using a separate higher-order rule."""
    x, w = leggauss(quadrature_order)
    t = (x+1)/2
    coeff = np.linalg.solve(legvander(2*np.asarray(mesh.t)-1,mesh.order-1).T,
                            legvander(x,mesh.order-1).T).T
    starts = np.asarray(mesh.starts)
    delta = np.asarray(mesh.ends) - starts
    length = np.linalg.norm(delta,axis=1)
    z = (starts[:,None,:] + t[None,:,None]*delta[:,None,:]).reshape(-1,2)
    weight = (length[:,None]*w[None,:]/2).ravel()
    normal = np.repeat(np.column_stack((delta[:,1],-delta[:,0]))/length[:,None],
                       len(x),axis=0)
    def reconstruct(v):
        a = v.reshape(len(starts),mesh.order,-1)
        return np.einsum('qi,pia->pqa',coeff,a).reshape(len(z),-1)
    return z,normal,weight,reconstruct(u),reconstruct(dn)

def boundary_potential(k, probes, data):
    z,normal,weight,u,dn = data
    dx = probes[:,None,:] - z[None,:,:]
    r = np.linalg.norm(dx,axis=2)
    g = -.25j*hankel2(0,k*r)
    deriv = -.25j*k*hankel2(1,k*r)*np.einsum('pij,ij->pi',dx,normal)/r
    return (g*weight)@dn - (deriv*weight)@u

def evaluate(meshes, traces, bare, outer, core, k, k_layer, contrast, angles):
    outer_data = resample(meshes['outer'],traces['u_outer'],traces['dn_outer'],24)
    core_data = resample(meshes['core'],traces['u_core'],traces['dn_core'],24)
    z,normal,w,u,dn = outer_data
    center = core.mean(axis=0)
    core_points = np.vstack((center, .8*center + .2*core[0],
                             .8*center + .2*core[len(core)//3]))
    size = np.max(np.linalg.norm(outer-center,axis=1))
    outside = center + np.array([[1.8,.2],[-1.5,.4],[0,1.7]])*size
    probes = np.vstack((core_points,outside))
    obs = np.deg2rad(np.arange(360))
    d_obs = np.column_stack((np.cos(obs),np.sin(obs)))
    radians = np.deg2rad(angles)
    d_inc = np.column_stack((np.cos(radians),np.sin(radians)))
    target = np.exp(1j*k*core_points@d_inc.T)
    repr_air = boundary_potential(k,core_points,outer_data)
    # Inside the PEC core and outside the outer interface, the bounded shell's
    # two contours give zero. Core normal in the trace API points into the shell.
    outer_only = boundary_potential(k_layer,probes,(z,normal,w,u,contrast*dn))
    shell = outer_only - boundary_potential(k_layer,probes,core_data)
    phases = np.exp(1j*k*d_obs@z.T)*w
    full = phases @ dn - 1j*k*(phases*(d_obs@normal.T))@u
    matched = full[angles,np.arange(len(angles))]
    forward = full[(angles+180)%360,np.arange(len(angles))]
    scattered = np.mean(abs(full)**2,axis=0)/4
    loss_from_far = forward.imag - scattered
    loss_from_trace = np.sum(w[:,None]*np.imag(np.conj(u)*dn),axis=0)
    return dict(full=full, monostatic=matched, solver_mono=bare, forward=forward,
                outer_green=repr_air, incident=target, shell_green=shell,
                shell_wrong_orientation=2*outer_only-shell,
                loss_far=loss_from_far, loss_trace=loss_from_trace,
                scattered=scattered, observation_deg=np.arange(360)), dict(
                    mono_rel_peak=float(np.max(abs(matched-bare))/np.max(abs(bare))),
                    ext_identity_abs=float(np.max(abs(repr_air-target))),
                    shell_identity_abs=float(np.max(abs(shell))),
                    shell_wrong_orientation_abs=float(np.max(abs(2*outer_only-shell))),
                    energy_abs=float(np.max(abs(loss_from_far-loss_from_trace))),
                    energy_over_max_extinction=float(np.max(abs(loss_from_far-loss_from_trace))/np.max(abs(forward.imag))),
                    absorption_range_far=[float(loss_from_far.min()),float(loss_from_far.max())],
                    absorption_range_trace=[float(loss_from_trace.min()),float(loss_from_trace.max())])

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('case',choices=['regular32','asymmetric','near_gap'])
    p.add_argument('order',type=int)
    p.add_argument('depth',type=int)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    document=json.loads((study/'fixtures'/f'{args.case}.json').read_text())
    outer=np.asarray(document['outer_ccw'])
    core=np.asarray(document['core_ccw'])
    freq=document['frequency_ghz']
    mat=complex(*document['eps_r'])
    mu=complex(*document['mu_r'])
    k=2*np.pi*freq*1e9/299792458.
    angles=np.array([0,19,45,89,133,181,237,309])
    result=solve(outer,core,freq,mat,mu,angles,order=args.order,depth=args.depth,
                 near_order=24,return_traces=True)
    fields={'angles_deg':angles}
    record={'case':args.case,'order':args.order,'depth':args.depth}
    for pol,contrast in [('TE',mat),('TM',mu)]:
        arrays,checks=evaluate(result['meshes'],result['trace_data'][pol],result['fields'][pol],
                               outer,core,k,k*np.sqrt(mat*mu),contrast,angles)
        record[pol]=checks
        fields.update({f'{pol}_{key}':value for key,value in arrays.items()})
    args.out.mkdir(parents=True,exist_ok=True)
    name=f'{args.case}-p{args.order}-d{args.depth}'
    (args.out/f'{name}.json').write_text(json.dumps(record,indent=2,allow_nan=False)+'\n')
    np.savez_compressed(args.out/f'{name}.npz',**fields)
    print(json.dumps(record),flush=True)

if __name__=='__main__':
    main()
