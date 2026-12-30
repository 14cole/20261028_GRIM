"""Reproduce and locate the largest phase-library rounding discrepancy."""
from bench import *
def db(z):return 10*np.log10(4*np.pi*abs(z)**2+1e-100)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as d:
        work=Path(d)
        mesh,coat=list(fixtures(work))[2]
        fields=[]
        for name,fn in [('stock',m._phase_integral),('native',native(work))]:
            m._phase_integral=fn
            run=m.estimate_body_from_mesh(mesh,units='meters',output_grim=work/f'{name}.grim',
                     frequencies_ghz=FREQ,azimuths_deg=AZ,elevations_deg=EL,coating=coat)
            with np.load(run['output']) as data:fields.append(data['rcs_complex'])
        x,y=map(db,fields)
        with (HERE/'weak.csv').open('w') as g:
            w=csv.writer(g,lineterminator='\n')
            w.writerow('pol GHz az el stock_dBsm native_dBsm signed_dB depth_dB'.split())
            for p,pol in enumerate(['VV','HH','VH']):
                i,j,k=np.unravel_index(abs(y-x)[:,:,:,p].argmax(),x.shape[:3])
                at=i,j,k,p
                w.writerow([pol,FREQ[k],AZ[i],EL[j],x[at],y[at],y[at]-x[at],x[:,j,k,p].max()-x[at]])
