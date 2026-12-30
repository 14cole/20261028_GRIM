"""Score plane waves, the two transfer directions and the Green function separately."""
from feedback import (HERE,AZ,EL,POL,GAPS,MESH,CAP,CHI,K,ETA0,PREF,A,np,
                      write,exact,collect,couple,special)
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

def db(x):
    return 10*np.log10(4*np.pi*abs(x)**2)

def rel(x,y):
    return np.linalg.norm(x-y)/np.linalg.norm(y)

def power(gap,ref):
    # Radiated power of an imposed point current, integrated over angle.
    # Check the real part of the reaction using energy conservation.
    u,w=np.polynomial.legendre.leggauss(48)
    x=K*A
    b=A+gap
    ell=np.arange(1,48)
    j=special.spherical_jn(ell,x)
    hb=special.spherical_jn(ell,K*b)-1j*special.spherical_yn(ell,K*b)
    dj=j+x*special.spherical_jn(ell,x,True)
    dh=dj-1j*(special.spherical_yn(ell,x)+x*special.spherical_yn(ell,x,True))
    inc=-1j*K/(4*np.pi*b)*(2*ell+1)*hb
    scat=-(inc*dj)/dh
    leg=np.array([special.eval_gegenbauer(l-1,1.5,u) for l in ell])
    amp=np.einsum("l,li->i", ETA0*1j**(ell+1)/K*scat,leg)
    far=np.sqrt(1-u*u)*(PREF*np.exp(1j*K*b*u)-amp)
    E=2*np.pi*np.dot(w,abs(far)**2)/ETA0
    compare=ETA0*K*K/(6*np.pi)-ref[-1].real
    return abs(E/compare-1)

def score():
    # The radiation damping term exhausts the point's incident work.
    assert abs((1/CHI).real/(ETA0*K**2/(6*np.pi))-1)<1.e-13
    samples=[]
    checks=[]
    transfer=[]
    hits=[]
    depth=[]
    gain=[]
    output={}
    for j,gap in enumerate(GAPS):
        mm=int(1000*gap)
        ref=exact(gap,136)
        second=exact(gap,112)
        baseline=couple(*ref)
        change=db(couple(*second))-db(baseline)
        energy=power(gap,ref)
        assert energy<1.e-11 and np.max(abs(change))<1.e-9
        checks.append(dict(gap_mm=mm,power_rel_error=energy,green_rel_change=rel(ref[-1],second[-1]),
               rcs_max_change_dB=np.max(abs(change)),green_re=ref[-1].real,green_im=ref[-1].imag,
               loop_re=(CHI*ref[-1]).real,loop_im=(CHI*ref[-1]).imag))
        for n in MESH:
            with np.load(HERE/f"transfer_{n}.npz") as held:
                z=dict(held)
            outputs={}
            for m in range(1,CAP+1):
                trial=collect(z,j,m)
                bare,incoming,outgoing,G=trial
                amplitude=couple(*trial)
                error=db(amplitude)-db(baseline)
                feedback_only=db(couple(*ref[:-1],G))-db(baseline)
                limerr=None
                if n==MESH[-1] and m in [7,14]:
                    with np.load(HERE/f"limited_{m}.npz") as limited:
                        independent=collect(limited,j,m)
                    limerr=np.max(abs(db(couple(*independent))-db(amplitude)))
                    assert limerr<1.e-6
                transfer.append(dict(n=n,gap_mm=mm,m=m,signed_modes=2*m+1,
                       green_re=G.real,green_im=G.imag,loop_re=(CHI*G).real,loop_im=(CHI*G).imag,
                       rel_G=rel(G,ref[-1]),rel_bare=rel(bare,ref[0]),rel_in=rel(incoming,ref[1]),
                       rel_out=rel(outgoing,ref[2]),reciprocity=rel(incoming,outgoing/PREF),
                       rel_total=rel(amplitude,baseline),max_abs_dB=np.max(abs(error)),
                       only_G_max_abs_dB=np.max(abs(feedback_only)),fresh_run_change_dB=limerr,
                       over_half=int(sum((abs(error)>.5).ravel())),over_three=int(sum((abs(error)>3).ravel()))))
                if m in (7,14,CAP):
                    outputs[f"M{m}"]=amplitude
            outputs["bare"]=bare
            outputs["one_pass"]=couple(*trial,False)
            outputs["exact"]=baseline
            output[mm,n]=outputs
            for method,field in outputs.items():
                if method=="exact":continue
                for i,p in enumerate(POL):
                    for e,el in enumerate(EL):
                        anchor=baseline[:,e,i]
                        reference=db(anchor)
                        result=db(field[:,e,i])
                        err=result-reference
                        err_full=db(outputs["M40"][:,e,i])-reference
                        dep=reference.max()-reference
                        common=dict(n=n,gap_mm=mm,pol=p,el_deg=el,method=method)
                        hits.append(dict(**common,count=len(AZ),max_abs_dB=max(abs(err)),
                              over_half=sum(abs(err)>.5),over_three=sum(abs(err)>3)))
                        for threshold in (.5,3):
                            fix=(abs(err)>threshold)&(abs(err_full)<=threshold)
                            lost=(abs(err)<=threshold)&(abs(err_full)>threshold)
                            gain.append(dict(**common,threshold=threshold,recovered=sum(fix),lost=sum(lost),
                                        worse_abs=sum(abs(err_full)>abs(err)+1.e-10)))
                        for low in (0,10,20,30,40):
                            keep=(dep>=low)&((dep<low+10)|(low==40))
                            depth.append(dict(**common,depth_min_dB=low,count=sum(keep),
                                      over_half=sum(abs(err[keep])>.5),over_three=sum(abs(err[keep])>3)))
                        for a,az in enumerate(AZ):
                            idx=a,e,i
                            samples.append(dict(**common,GHz=3,az_deg=az,
                                 exact_re=baseline[idx].real,exact_im=baseline[idx].imag,
                                 trial_re=field[idx].real,trial_im=field[idx].imag,
                                 exact_dBsm=reference[a],trial_dBsm=result[a],error_dB=err[a],
                                 depth_dB=dep[a],series_change_dB=change[idx]))
    for file,rows in [("levels",samples),("checks",checks),("convergence",transfer),("summary",hits),
                       ("depth",depth),("gains",gain)]:
        write(f"{file}.csv",rows)
    return output,transfer

def plot(output,transfer):
    fig,ax=plt.subplots(2,2,constrained_layout=True,figsize=(10.8,6.5))
    for j,gap in enumerate(GAPS):
        mm=int(1000*gap)
        for n,color in zip(MESH,["#995b1a","#047c87"]):
            rows=[r for r in transfer if r["gap_mm"]==mm and r["n"]==n]
            m=[r["m"] for r in rows]
            ax[0,j].semilogy(m,[r["rel_G"] for r in rows],'.-',c=color,label=f"{n} elements")
            ax[1,j].semilogy(m,[r["max_abs_dB"] for r in rows],'.-',c=color)
        ax[0,j].set_title(f"{mm} mm gap")
        if j==0:
            ax[0,j].set_ylabel("Relative self-field error")
            ax[1,j].set_ylabel("Largest RCS error (dB)")
            ax[0,j].legend()
        for k in [0,1]:
            ax[k,j].grid(alpha=.25)
            ax[k,j].axvline(7,color="#555555",ls="--",lw=1.1)
            ax[k,j].axvline(14,color="#555555",ls=":",lw=1.3)
            ax[k,j].axhline(.01 if k==0 else .5,color="#b1413a",ls="--",lw=1.25)
        ax[1,j].set_xlabel("Highest absolute order")
        curves=output[mm,MESH[-1]]
        view,panel=plt.subplots(4,2,sharex=True,constrained_layout=True,figsize=(12,8.2))
        for e,el in enumerate(EL):
            for p,pol in enumerate(POL):
                a,b=panel[2*e:2*e+2,p]
                a.set_title(f"{pol} at {el:g}° elevation")
                anchor=db(curves["exact"][:,e,p])
                for key,label,color,ls in [("exact","Analytic","#1d2a30","-"),("bare","Bare sphere","#888888",":"),
                     ("one_pass","Without feedback","#bc4b3b","-"),("M7","M = 7","#926d19","-"),
                     ("M14","M = 14","#3952ae","-"),("M40","M = 40","#009688","--")]:
                    y=db(curves[key][:,e,p])
                    a.plot(AZ,y,ls=ls,label=label,c=color,lw=2.3 if key=="exact" else 1.35)
                    if key!="exact":
                        b.plot(AZ,y-anchor,ls=ls,c=color,lw=1.35)
                if p==0 and e==0:
                    a.set_ylim(-24.72,-24.52)
                    b.set_ylim(-.01,.01)
                    b.axhline(0,color="#aaa",lw=.8)
                for chart in [a,b]:
                    chart.grid(alpha=.24)
                    chart.set_xlim(0,360)
                    chart.set_xticks(np.arange(0,361,45))
                if p==0:
                    a.set_ylabel("Level (dBsm)")
                    b.set_ylabel("Test − analytic (dB)")
                if e==1:b.set_xlabel("Azimuth (degrees)")
        view.suptitle(f"PEC sphere and lossless point, 3 GHz, {mm} mm gap, 96 meridian elements")
        view.legend(*panel[0,0].get_legend_handles_labels(),loc="outside lower center",ncol=6,fontsize=9)
        view.savefig(HERE/f"levels_{mm}.png",dpi=130)
        plt.close(view)
    fig.savefig(HERE/"convergence.png",dpi=130)
    plt.close(fig)

if __name__=="__main__":
    plot(*score())
