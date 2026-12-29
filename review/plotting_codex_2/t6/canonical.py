"""Canonical responses for level conversion, sector statistics and origin focus."""
import csv
from pathlib import Path

import numpy as np
from scipy import special as sp

C = 299792458.
OUT = Path(__file__).parent
F = np.linspace(8e9,12e9,101)
AZ = np.linspace(-10,10,101)


def sphere(k, radius, terms=32):
    x = k*radius
    n = np.arange(1,terms+1)[:,None]
    j = sp.spherical_jn(n,x)
    h = j+1j*sp.spherical_yn(n,x)
    jp = j+x*sp.spherical_jn(n,x,True)
    hp = jp+1j*(sp.spherical_yn(n,x)+x*sp.spherical_yn(n,x,True))
    return np.sqrt(np.pi)/k*np.sum((-1)**n*(2*n+1)*(jp/hp-j/h),axis=0)


def cylinder(k,radius,axial_e,terms=32):
    x = k*radius
    n = np.arange(terms+1)[:,None]
    mode = sp.jv(n,x)/sp.hankel1(n,x) if axial_e else sp.jvp(n,x)/sp.h1vp(n,x)
    return np.sqrt(4/k)*np.sum((-1)**n*np.where(n==0,1,2)*mode,axis=0)


def plate(k):
    a,b = .6,.3
    t=np.radians(AZ[:,None])
    return a*b*k/np.sqrt(np.pi)*np.cos(t)*np.sinc(a*k*np.sin(t)/np.pi)


def db(power):
    return 10*np.log10(power)


def cases():
    k = 2*np.pi*F/C
    # With tiny ka the sphere limit follows from its first two dipoles.
    ray_k = np.array([.001])
    np.testing.assert_allclose(abs(sphere(ray_k,1,6))**2,9*np.pi*ray_k**4,rtol=1e-5,atol=0)
    for name, fn in (("sphere25",lambda n:sphere(k,.0125,n)),
                     ("sphere45",lambda n:sphere(k,.0225,n)),
                     ("cylinder_E",lambda n:cylinder(k,.0225,True,n)),
                     ("cylinder_H",lambda n:cylinder(k,.0225,False,n))):
        response=fn(32)
        np.testing.assert_allclose(fn(48),response,rtol=1e-11)
        yield name, np.tile(response,(len(AZ),1))
    yield "plate", plate(k).astype(complex)


def run():
    rows=[]
    details=[]
    signals=list(cases())
    import miepython
    assert miepython.__version__=="3.0.2"
    external=[]
    for (name,field),radius in zip(signals,(.0125,.0225)):
        k = 2*np.pi*F/C
        qback = miepython.efficiencies_mx(-1j,k*radius)[2]
        simulated=db(qback*np.pi*radius**2)
        external.append([name,simulated[len(F)//2],np.max(abs(simulated-db(abs(field[0])**2)))])
    with (OUT/"mie.csv").open("w",newline="") as h:
        writer=csv.writer(h,lineterminator="\n")
        writer.writerow(["case","miepython_10GHz_dbsm","max_error_vs_series_db"])
        writer.writerows(external)
    for name,field in signals:
        cyl=name.startswith("cylinder")
        units="dBke" if cyl else "dBsm"
        power=np.real(field)**2+np.imag(field)**2
        expected_mean=db(power.mean())
        expected_center=db(abs(field.mean())**2)
        expected=db(power*(2*np.pi*F/C if cyl else 1))
        from GRIM_Backend.datasets.grid import RcsGrid
        from GRIM_Backend.plotting.modes import isar_mode, sector_stats_mode as stats, common
        data = RcsGrid(AZ,[0.],F/1e9,["VV"],rcs=field[:,None,:,None],
                       units=dict(azimuth="deg",elevation="deg",frequency="GHz",rcs_log_unit=units))
        values=data.rcs_slice((slice(None),0,slice(None),0))
        got=data.rcs_to_display_db(values,F/1e9,eps=0)
        np.testing.assert_allclose(got,expected,atol=1e-9)
        each=abs(got-expected)
        for i,f in enumerate(F):
            details.append([name,f/1e9,units,expected[len(AZ)//2,i],got[len(AZ)//2,i],each[:,i].max()])
        cut=stats.SectorCut(name,data,AZ,np.arange(len(AZ)),0,np.arange(len(F)),0,(),
                            common.Sector(-10.,20.,360.),"full")
        got_mean=db(stats.cut_statistics(cut,90)["mean"])
        np.testing.assert_allclose(got_mean,expected_mean,atol=1e-9)
        got_center=np.nan
        if not cyl:
            band=isar_mode.form_isar(data,window="Rectangular",reconstruction="backprojection",
                                     aperture_mode="coherent",scene_half_extent_m=(.5,.5))[0][0]
            ix,iy=(np.argmin(abs(band[axis+"_range"])) for axis in ("x","y"))
            got_center=db(float(band["magnitude"][ix,iy])**2)
            np.testing.assert_allclose(got_center,expected_center,atol=.001)
        # Mean levels in dB relative to 1 m for cylinders, 1 m² for others.
        rows.append([name,units,got[len(AZ)//2,len(F)//2],each.max(),expected_mean,got_mean,
                     expected_center if not cyl else np.nan,got_center])
    for file,head,data in (
            ("canonical.csv","case,unit,at_10GHz_0deg,max_db_error,mean_ref_db,mean_grim_db,origin_ref_dbsm,origin_grim_dbsm",rows),
            ("frequency.csv","case,f_GHz,unit,ref_0deg,grim_0deg,max_abs_db_over_az",details)):
        with (OUT/file).open("w",newline="") as h:
            writer=csv.writer(h,lineterminator="\n")
            writer.writerow(head.split(","))
            writer.writerows(data)


if __name__=="__main__":
    run()
