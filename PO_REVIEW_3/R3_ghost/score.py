"""Compare the signed CFIE response with a separate Mie series on the sphere."""
from local import HERE,MESH,GAPS,PHI,AZ,CAP,csv,np,exact,synth,write
import matplotlib
matplotlib.use("Agg")
from matplotlib import pyplot as plt

TAGS=("current","far")
UNITS=("A/m","V")
def relative(y,ref):
    return np.linalg.norm(y-ref,axis=-1)/np.linalg.norm(ref,axis=-1)

def db(y):
    return 20*np.log10(np.maximum(1.e-100,abs(y)))

def limited(series,m):
    orders=np.arange(-m,m+1)
    return np.einsum("mp,im->ip",np.exp(1j*np.outer(orders,PHI)),series[:,orders])

def test():
    records=list(csv.DictReader((HERE/"systems.csv").open()))
    stop,auto=[int(records[0][k]) for k in ("plain_stop","plain_cap")]
    assert {int(v["plain_stop"]) for v in records}=={stop}
    assert {int(v["plain_cap"]) for v in records}=={auto}
    series={n:np.load(HERE/f"signed_{n}.npy") for n in MESH}
    counts=[]
    samples=[]
    diagnostics=[]
    depths=[]
    fig,axes=plt.subplots(2,2,figsize=(12,6.8),constrained_layout=True)
    for i,gap in enumerate(GAPS):
        gap_mm=int(round(1000*gap))
        ref=exact(gap,136)
        other=exact(gap,112)
        nphi=1024
        fourier=np.fft.fft(exact(gap,136,np.arange(nphi)*(2*np.pi/nphi)),axis=-1)/nphi
        checks=limited(fourier,136)
        assert np.max(abs(checks-ref))<1.e-11
        view,sub=plt.subplots(4,2,figsize=(12,8.6),constrained_layout=True,sharex=False)
        for j,label in enumerate(TAGS):
            ax=axes[j,i]
            ax.set_title(f"{gap_mm} mm gap, "+("surface current" if j==0 else "scattered far field"))
            ax.set_yscale('log')
            ax.set_ylim(1.e-6,1.5)
            ax.set_xlim(.7,CAP+.1)
            ax.grid(alpha=.27)
            ax.set_xlabel("Highest signed order retained in each direction")
            if i==0: ax.set_ylabel("Relative complex 2-norm error")
            ax.axvline(stop,color="#aa3a37",linestyle="--",lw=1.6,label=f"Plane-wave stop {stop}")
            ax.axvline(auto,color="#777777",linestyle=":",lw=2,label=f"Plane-wave cap {auto}")
            for k in (0,2):
                sub[k,j].plot(AZ,db(ref[j]),c="black",lw=2.6,label="Exact sphere")
                sub[k,j].set_ylabel(f"dB re 1 {UNITS[j]}")
                if j==0: sub[k+1,j].axhspan(-3,3,color="#e3eee5")
                sub[k+1,j].set_ylabel("Test − exact (dB)")
                sub[k+1,j].axhline(0,c="#555555",lw=.5)
            sub[0,j].set_title("Surface current" if j==0 else "Scattered far field")
            sub[2,j].set_title("Near the source direction")
            sub[3,j].set_xlabel("Azimuth (degrees)")
            diagnostics.append(dict(gap_mm=gap_mm,component=label,series_change=relative(other[j],ref[j]),
                                max_series_change_dB=np.max(abs(db(other[j])-db(ref[j]))),
                                fourier_check=np.max(abs(checks[j]-ref[j])),
                                max_odd_defect=abs(series[MESH[-1]][1:CAP+1,i,j]+series[MESH[-1]][-1:-CAP-1:-1,i,j]).max()))
        grid=np.arange(1,CAP+1)
        exact_cuts=np.stack([limited(fourier,m) for m in grid])
        error=relative(exact_cuts,ref)
        for j in range(2):
            axes[j,i].plot(grid,np.maximum(error[:,j],1e-9),c="#24292c",lw=2.5,label="Exact truncated")
        for n,shade in zip(MESH,["#bc8019","#067c92"]):
            cuts=np.stack([synth(series[n],m)[i] for m in grid])
            total=relative(cuts,ref)
            mesh_error=relative(cuts,exact_cuts)
            for j in range(2):
                axes[j,i].plot(grid,total[:,j],".-",lw=1.35,color=shade,label=f"GHOST {n} elements")
            for m,y in zip(grid,cuts):
                for j,label in enumerate(TAGS):
                    reference=db(ref[j])
                    level=db(y[j])
                    signed=level-reference
                    depth=max(reference)-reference
                    missed=abs(signed)>3.
                    half=abs(signed)>.5
                    counts.append(dict(n=n,gap_mm=gap_mm,component=label,m=m,number_modes=2*m+1,
                        error=total[m-1,j],ideal_truncation=error[m-1,j],fixed_order_disagreement=mesh_error[m-1,j],
                        over_half=int(sum(half)),over_three=int(sum(missed)),max_abs_dB=max(abs(signed))))
                    if m not in (stop,auto,CAP): continue
                    for idx,angle in enumerate(AZ):
                        r=ref[j,idx]
                        trial=y[j,idx]
                        samples.append(dict(n=n,gap_mm=gap_mm,component=label,unit=UNITS[j],m=m,az_deg=angle,el_deg=0,
                             ref_re=r.real,ref_im=r.imag,trial_re=trial.real,trial_im=trial.imag,
                             ref_dB=reference[idx],trial_dB=level[idx],signed_error_dB=signed[idx],depth_dB=depth[idx],
                             ref_change_dB=abs(db(other[j,idx])-reference[idx])))
                    for d in (0,10,20,30,40):
                        mask=(depth>=d)&((depth<d+10)|(d==40))
                        depths.append(dict(n=n,gap_mm=gap_mm,component=label,m=m,depth_min_dB=d,count=sum(mask),
                                           over_half=sum(mask&half),over_three=sum(mask&missed)))
                    if n!=MESH[-1]:continue
                    color={stop:"#b64649",auto:"#3a62a1",CAP:"#03827b"}[m]
                    style="--" if m==CAP else "-"
                    for k,mask in [(0,AZ<=360),(2,AZ<=45)]:
                        sub[k,j].plot(AZ[mask],level[mask],style,c=color,lw=1.55,label=f"|m| ≤ {m}")
                        sub[k+1,j].plot(AZ[mask],signed[mask],style,c=color,lw=1.55)
        for k,row in enumerate(sub):
            for ax in row:
                ax.set_xlim((0,360) if k<2 else (0,45))
                ax.grid(alpha=.22)
        view.suptitle(f"3 GHz radial dipole, {gap_mm} mm gap, {MESH[-1]} meridian elements")
        sub[0,0].legend(ncol=2,fontsize=8)
        view.savefig(HERE/f"equator_{gap_mm}.png",dpi=125)
        plt.close(view)
    axes[0,0].legend(ncol=2,fontsize=8)
    fig.savefig(HERE/"modes.png",dpi=125)
    plt.close(fig)
    write("convergence.csv",counts)
    write("levels.csv",samples)
    write("depth.csv",depths)
    write("series_check.csv",diagnostics)

if __name__=="__main__":
    test()
