"""Cross-check the circular modal system with independent radial ODE shooting and finite-range fields."""
import argparse
import json
from pathlib import Path
import sys
import numpy as np
from scipy import integrate, optimize, special
from coated_reference import C0, bare_fields, modes, medium_index


def ode_modes(hz, a, b, eps, mu, pol, order):
    # Integrate the shell in t=r/b using (u, w=t du/dt). Only q^2 appears.
    k = 2*np.pi*hz/C0
    n = np.arange(order+1)
    q2 = (k*b)**2*eps*mu
    alpha = eps if pol=="TE" else mu
    initial = np.zeros((2,len(n)),complex)
    initial[0 if pol=="TE" else 1] = 1.
    count = len(n)
    def rhs(t,flat):
        u,w = flat[:count],flat[count:]
        return np.r_[w/t,(n**2/t-q2*t)*u]
    if a!=b:
        sol = integrate.solve_ivp(rhs,(a/b,1.),initial.ravel(),method="DOP853",rtol=3e-13,atol=1e-14)
        if not sol.success:
            raise ArithmeticError(sol.message)
        u,w = sol.y[:,-1].reshape(2,-1)
    else:
        u,w = initial
    z=k*b
    flux=w/(z*alpha)
    return (flux*special.jv(n,z)-u*special.jvp(n,z))/(u*special.h2vp(n,z)-flux*special.hankel2(n,z))


def angular_sum(c):
    return -4j*(c[0] + 2*((-1.)**np.arange(1,len(c)))@c[1:])


def finite_range(hz,c,angles,center,radius):
    """Evaluate a finite-distance scattered field; no translated far-field formula is used."""
    center=np.asarray(center)
    phi=np.deg2rad(angles)
    dirs=np.column_stack([np.cos(phi),np.sin(phi)])
    k=2*np.pi*hz/C0
    xy=radius*dirs-center
    rho=np.linalg.norm(xy,axis=1)
    dr=(-2*radius*(dirs@center) + center@center)/(rho+radius)
    psi=np.arctan2(xy[:,1],xy[:,0])-phi
    n=np.arange(1-len(c),len(c))
    harmonics=special.hankel2e(n[:,None],k*rho[None,:])/special.hankel2e(0,k*radius)
    summed=(1j**n*c[abs(n)]) @ (np.exp(1j*n[:,None]*psi)*harmonics)
    return -4j*summed*np.exp(1j*k*(dirs@center-dr))


def rel(x,y):
    return float(np.max(abs(x-y))/np.max(abs(y)))


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("checkout",type=Path)
    parser.add_argument("output",type=Path)
    args=parser.parse_args()
    args.output.mkdir(exist_ok=False)
    sys.path.insert(0,str(args.checkout.resolve()/"tools/GHOST"))
    from ghost_backend.validation.cylinder import sigma_coated_pec_cylinder,pec_cylinder_backscatter_amplitude

    angles=np.arange(0.,360.,2.)
    center=np.array([.013,-.009])
    fields={"angles_deg":angles}
    rows={}
    def record(name,hz,a,b,eps,mu,center_here):
        amplitudes=bare_fields(hz,a,b,eps,mu,angles,center_here)
        k=2*np.pi*hz/C0
        for pol,B in amplitudes.items():
            c=modes(hz,a,b,eps,mu,pol)
            q=ode_modes(hz,a,b,eps,mu,pol,len(c)-1)
            plus=modes(hz,a,b,eps,mu,pol,extra=9)
            d={"frequency_hz":hz,"core_radius":a,"outer_radius":b,"center_m":list(center_here),
               "eps":[float(np.real(eps)),float(np.imag(eps))],"mu":[float(np.real(mu)),float(np.imag(mu))],
               "orders_0_through":len(c)-1,"ode_coefficients_absolute_max":float(np.max(abs(q-c))),
               "ode_center_amplitude_relative":float(abs(angular_sum(q)-angular_sum(c))/abs(angular_sum(q))),
               "nine_additional_modes_relative":float(abs(angular_sum(c)-angular_sum(plus))/abs(angular_sum(plus))),
               "largest_outgoing_incoming_ratio":float(np.max(abs(1+2*c))),
               "smallest_outgoing_incoming_ratio":float(np.min(abs(1+2*c)))}
            sigma=sigma_coated_pec_cylinder(a,b,eps,mu,hz,pol)
            d["production_analytic_width_error"]=float(abs(abs(B[0])**2/(4*k)-sigma)/sigma)
            assert d["ode_coefficients_absolute_max"]<2e-10
            assert d["ode_center_amplitude_relative"]<2e-10
            assert d["nine_additional_modes_relative"]<2e-12
            assert d["production_analytic_width_error"]<2e-10
            assert np.max(abs(1+2*c)) <= 1+2e-13
            if eps.imag==0 and mu.imag==0:
                assert np.max(abs(abs(1+2*c)-1))<1e-12
            fields[f"{name}_{pol}"]=B
            fields[f"{name}_{pol}_modal"]=c
            fields[f"{name}_{pol}_ode_modal"]=q
            rows[f"{name}_{pol}"]=d
    a,b=.031,.043
    for name,hz,eps,mu in (
        ("nominal",2.5e9,2.6-.12j,1.15-.04j),
        ("high",12e9,2.6-.12j,1.15-.04j),
        ("stronger_loss_mu",6.1e9,1.8-.65j,2.7-.35j),
        ("lossless",4e9,2.6+0j,1.15+0j),
        ("double_negative",4.2e9,-2.4-.08j,-1.2-.02j),
    ):
        record(name,hz,a,b,eps,mu,center)
    record("shared_circumscribing_circle",2.5e9,.035,.05,2.6-.12j,1.15-.04j,np.array([.011,-.007]))
    for name,pol,innerz in (
        ("core_Y0_zero","TM",optimize.brentq(lambda x:special.yv(0,x),.8,1.)),
        ("core_Y0prime_zero","TE",optimize.brentq(lambda x:special.yvp(0,x),2.0,2.4)),
    ):
        hz=innerz*C0/(2*np.pi*np.sqrt(2.6*1.15)*a)
        record(name,hz,a,b,2.6+0j,1.15+0j,center)
        rows[f"{name}_{pol}"]["zero_core_bessel_value"]=float(special.yv(0,innerz) if pol=="TM" else special.yvp(0,innerz))

    # Locate a lossless unit-strength partial wave on this fixed shell. ODE
    # and energy conservation then independently check the harmonic coefficient.
    for pol in ("TE","TM"):
        grid=np.linspace(1e9,12e9,180)
        def coeff(hz):return modes(hz,a,b,2.6,1.15,pol)[0]
        brackets=[(x,y) for x,y in zip(grid[:-1],grid[1:]) if coeff(x).imag*coeff(y).imag<0]
        roots=[optimize.brentq(lambda f: coeff(f).imag,x,y) for x,y in brackets]
        hz=next(f for f in roots if abs(coeff(f))>.999)
        name=f"unit_partial_wave_{pol}"
        record(name,hz,a,b,2.6+0j,1.15+0j,center)
        mode=coeff(hz)
        rows[f"{name}_{pol}"]["tested_mode_zero"]=[float(mode.real),float(mode.imag)]
        assert abs(mode+1)<1e-12

    hz=2.5e9
    record("no_contrast",hz,a,b,1+0j,1+0j,center)
    for pol in ("TE","TM"):
        k=2*np.pi*hz/C0
        phase=np.exp(2j*k*(center[0]*np.cos(np.deg2rad(angles))+center[1]*np.sin(np.deg2rad(angles))))
        pec=pec_cylinder_backscatter_amplitude(a,hz,pol)*phase
        zero=bare_fields(hz,a,a,3.4-.28j,1.31-.07j,angles,center)[pol]
        thickness={}
        for width in (1e-2,1e-4,1e-6,1e-8):
            near=bare_fields(hz,a,a*(1+width),3.4-.28j,1.31-.07j,angles,center)[pol]
            thickness[str(width)]=rel(near,pec)
        near_errors=list(thickness.values())
        assert all(e2<e1*.05 for e1,e2 in zip(near_errors,near_errors[1:]))
        assert rel(fields[f"no_contrast_{pol}"],pec)<1e-12 and rel(zero,pec)<1e-12
        rows[f"bare_controls_{pol}"]={"no_contrast_field_relative":rel(fields[f"no_contrast_{pol}"],pec),
                                     "zero_thickness_field_relative":rel(zero,pec),"relative_thickness_vs_bare":thickness}
        B=fields[f"nominal_{pol}"]
        c=fields[f"nominal_{pol}_modal"]
        near=finite_range(hz,c,angles,center,b*1e4)
        far=finite_range(hz,c,angles,center,b*2e4)
        limit=2*far-near
        rows[f"finite_range_{pol}"]={"first_relative":rel(near,B),"second_relative":rel(far,B),
                                    "extrapolated_relative":rel(limit,B),"radii_m":[b*1e4,b*2e4]}
        assert rel(far,B)<.51*rel(near,B) and rel(limit,B)<1e-7
        fields[f"nominal_{pol}_finite_range_limit"]=limit
    (args.output/"controls.json").write_text(json.dumps(rows,indent=2)+"\n")
    np.savez_compressed(args.output/"control_fields.npz",**fields)
    print(json.dumps({k:v for k,v in rows.items() if k.startswith(("bare_controls","finite_range"))},indent=2))
    print("Validated",len(rows),"control rows.")

if __name__=="__main__":
    main()
