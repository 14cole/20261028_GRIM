"""Feed the same real pair differences into the transfer with an air description."""
from airlimit import *
from score import Replay,db,write
def main():
    r=Replay(root/'runs'/'metal_16_meters')
    bare=r.fit(r.d)[0]
    rows=[]
    for d in (.01,.02,.04,.06):
        for unit in ['meters','inches']:
            for n in (16,32):
                text=airtext(unit,d,n)
                if d==.02 and n==16 and unit=='meters':(root/'air.geo').write_text(text)
                snap=build_geometry_snapshot(*parse_geometry(text))
                skin,radii,jobs=ft._runs(snap,unit,10,True,1.5)
                _,_,mat,scale=prepare_geometry(jobs[-1][3],None,unit,mode='bor')
                assert np.max(abs(np.array(radii)*scale-r.r))<1.e-14
                with warnings.catch_warnings(record=True) as warnings_:
                    warnings.simplefilter('always')
                    vv,hh=ft.skin_admittances(skin,mat,10,scale,looks)
                expected=1j*np.cos(np.deg2rad(looks))*np.tan(2*np.pi*d*np.cos(np.deg2rad(looks)))
                expected[-1]=0.
                assert np.max(abs(vv[:-1]-expected[:-1]))<1.e-10
                for law,a in [('input',vv),('finite',expected),('bare',np.zeros_like(vv))]:
                    fit,_=ft.endless_skin(r.d[:,0,:len(looks)],radii,r.k*scale,looks,a)
                    for theta in (89.,89.9,90.):
                        j=int(np.where(looks==theta)[0][0])
                        ref=r.ref[0,j];peak=abs(r.ref[0]).max()
                        rows.append(dict(unit=unit,d=d,input_chords=n,law=law,theta=theta,admittance=a[j],got_m=abs(fit[j]),expected_m=abs(ref),error_db=db(fit[j]/ref) if fit[j] else '-inf',depth_db=-db(ref/peak),mag_pct=100*abs(abs(fit[j])-abs(ref))/peak))
                    if n==16 and d==.02 and unit=='meters':print(law,rows[-1])
                    if law=='input':assert np.isnan(a[-1]) and fit[-1]==0 and warnings_
                    else:assert abs(fit[-1]-bare[0,-1])<1e-13
    write(root/'air.csv',rows)
if __name__=='__main__':main()
