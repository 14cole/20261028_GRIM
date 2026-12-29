"""Drive the Assembly adapter at and near end-on, on synthetic 2-D data."""
import sys
import csv
import tempfile
from pathlib import Path
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'p1'))
from fixed import write, Vehicle, _load_grim
from GRIM_Backend.tests.test_assembly_features import write_line_response, write_stl

F = 3.0
C = 299792458.
L = .0254
AZ = np.array([-1.,-.251,-.25,-.249,-.01,-1e-5,-1e-6,-1e-7,-6e-8,-5e-8,-1e-8,
               0.,1e-8,5e-8,6e-8,1e-7,1e-6,1e-5,.01,.1,1.,2.,5.,10.,20.,30.,45.,60.,90.,179.,180.])

def run(az,normal,law,slant,low=.3):
    with tempfile.TemporaryDirectory() as temp:
        root=Path(temp)
        body=write(root/'body.grim',[F],az,np.zeros((1,2,len(az)),complex))
        angles=np.arange(0.,181.,5.)
        axis=np.linspace(low,F,271)
        row=np.ones((len(angles),len(axis)))
        if law=='square': row*= (axis/F)**2
        line=root/'line.grim'
        write_line_response(line,angles,axis,-row,2*row)
        places=root/'line.csv'
        direction='0,0,1' if normal=='z' else '0,1,0'
        places.write_text(f'x,y,z,nx,ny,nz\n-0.5,0,0,{direction}\n0.5,0,0,{direction}\n')
        mesh=root/'flat.stl'
        plate=np.array([[[-3.,-3.,0.],[3.,-3.,0.],[0.,3.,0.]]])
        if normal=='y':
            plate=plate[:,::-1,[0,2,1]]
        write_stl(mesh,plate)
        car=Vehicle(body,mesh,shadow=False)
        car.add_line(line,places,correct_slant=slant)
        result=car.build(root/'assembly.grim')
        rows=_load_grim(str(result.output_path))
        np.testing.assert_allclose(rows['azimuths'],az,atol=1e-15)
        return rows['_amp'][:,0,0,:2]


def record():
    import matplotlib
    matplotlib.use('Agg')
    import matplotlib.pyplot as plt
    angles=np.unique(np.r_[AZ, np.linspace(.01,15.,100), np.arange(16.,90.), 5.65e-8,5.8e-8])
    cases=[('constant',False,.3),('constant',True,.3),('square',False,.3),
           ('square',True,.3),('square',True,.03)]
    traces=[]
    def db(x):
        with np.errstate(divide='ignore'):
            return 20*np.log10(abs(x)*np.sqrt(4*np.pi))
    with open('line.csv','w',newline='') as fh:
        w=csv.writer(fh)
        w.writerow(['law','correct_slant','min_GHz','GHz','pol','az_deg','el_deg',
                    'grim_abs_F_m','grim_dBsm','continued_law_dBsm','down_from_continued_peak_dB',
                    'grim_minus_continued_dB','within3_nonzero_ref'])
        for law,on,low in cases:
            fields=run(angles,'z',law,on,low)
            # Analytic finite-length integral of the prescribed B. Continue
            # the input law all the way to zero transverse frequency.
            rad=np.radians(angles)
            projected=np.where(np.abs(angles)%180==0,0.,abs(np.sin(rad)))
            window=L*np.sinc(2*F*1e9*L/C*np.cos(rad))/(4*np.pi)
            weight=projected[:,None]**2 if law=='square' else 1.
            continued=window[:,None]*np.array([2.,1.])*weight
            actual=db(fields)
            baseline=db(continued)
            down=baseline.max(axis=0)-baseline
            with np.errstate(invalid='ignore'):
                err=actual-baseline
            keep=np.isfinite(baseline)
            print(law,on,low,'within3',np.sum(abs(err[keep])<=3),keep.sum(),
                  'zero reference matches',np.sum((fields==0)&~keep))
            for j,pol in enumerate(['VV','HH']):
                for i,a in enumerate(angles):
                    w.writerow([law,int(on),low,F,pol,a,0.,abs(fields[i,j]),actual[i,j],
                                baseline[i,j],down[i,j],err[i,j] if keep[i,j] else '',
                                int(abs(err[i,j])<=3) if keep[i,j] else ''])
            traces.append(actual[:,0])
            # Re-run selected angles in a separate build (fewer than 16
            # looks, to check scalar vs batched assembly).
            ids=np.flatnonzero(np.isin(angles,[-1.,-5e-8,0.,5.65e-8,5.8e-8,1.,10.,90.,180.]))
            scalar=run(angles[ids],'z',law,on,low)
            np.testing.assert_allclose(scalar,fields[ids],atol=1e-14,rtol=1e-12)
            if law=='constant' or not on:
                hot=abs(np.sin(rad))>1e-9
                predicted=window[:,None]*np.array([2.,1.])*hot[:,None]
                print('worst abs F mismatch',abs(fields-predicted).max())
                np.testing.assert_allclose(fields,predicted,atol=1e-14)
    fig,(ax,bx)=plt.subplots(1,2,figsize=(10.3,4.3),width_ratios=[1,1.65])
    fig.suptitle('Synthetic straight line  •  1 inch, 3 GHz, VV, elevation 0°',fontweight='bold')
    near=(angles>=0)&(angles<=1e-7)
    ax.scatter(angles[near]*1e9,np.power(10,traces[1][near]/20)*1000/np.sqrt(4*np.pi),color='#136a78')
    ax.axvline(1e9*np.degrees(np.arcsin(1e-9)),color='#7b503e',ls='--')
    ax.set(title='Constant coefficient',xlabel='Azimuth (billionths of a degree)',ylabel='GRIM |F| (mm)')
    visible=angles>=.01
    visible &= angles<=15.
    for arr,label,col,style in [(traces[2],'Off','#233d60','-'),(traces[3],'On, minimum 0.30 GHz','#b73820','-'),
                                (traces[4],'On, minimum 0.03 GHz','#008076','-'),
                                (baseline[:,0],'Law continued to zero','#242424','--')]:
        bx.semilogx(angles[visible],arr[visible],color=col,ls=style,label=label)
    bx.legend(loc='lower right',frameon=False,fontsize=9)
    bx.set(title='Coefficient proportional to frequency squared',xlabel='Azimuth (degrees)',ylabel='Line alone (dBsm)')
    for a in [ax,bx]:
        a.grid(alpha=.22)
        a.spines[['top','right']].set_visible(False)
    fig.tight_layout()
    fig.savefig('line.png',dpi=140)
    plt.close(fig)

if __name__=='__main__':
    record()
