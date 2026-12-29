"""End-to-end checks at physical coordinates, never relying on channel ordering."""
import csv
from pathlib import Path
from exact import *
from GRIM_Backend.datasets.api import RcsGrid
from GRIM_Backend.scripting.plotting import plot_datasets
from GRIM_Backend.plotting.modes.isar_mode import form_isar
from GRIM_Backend.isar.quality import physical_coefficients
from ghost_backend.io.viewer_bridge import field_amplitude
from ghost_backend.assembly.fields import make_delta_grim,sum_features,export_radar_grim

records=[]

def check(tag,v,z,peak_only=False,record=True):
    v,z=np.asarray(v),np.asarray(z)
    assert v.shape==z.shape and np.isfinite(v).all(),tag
    pk=np.max(abs(z))
    keep=abs(z)>=pk*.01
    if peak_only:
        keep=abs(z)==pk
    rel=v[keep]/z[keep]
    delta=np.max(abs(20*np.log10(abs(rel))))
    phase=np.max(abs(np.angle(rel,deg=True)))
    pct=100*np.max(abs(v-z))/pk
    if record:
        print(tag,'dB, deg, peak %',*['%.8g'%x for x in (delta,phase,pct)])
        records.append((tag,delta,phase,pct))
    assert delta<=.2 and phase<=2 and pct<=2,(tag,delta,phase,pct)

def faults(z):
    for label,a in [('phase+3deg',z.copy()*np.exp(3j*np.pi/180.)),
                    ('channels reversed',z.copy()[:,:,::-1]),
                    ('negative azimuth',z.copy()[(-np.arange(len(AZ)))%len(AZ)]),
                    ('phase sign',np.conj(z.copy()))]:
        try:
            check(label,a,z,record=False)
        except AssertionError as e:
            print('caught',e)
        else:
            raise AssertionError(label)

def plots(grid,pol,name):
    result=[]
    for phase in (False,True):
        fig=plot_datasets([(name,grid)],mode='azimuth_rect',azimuths=AZ,elevations=[0.],
                          frequencies=F,polarization=pol,phase=phase)
        ax=fig.axes[0]
        assert ('deg' if phase else 'dBke') in ax.get_ylabel()
        assert len(ax.lines)==len(F)
        vec=[]
        for ln,f in zip(ax.lines,F):
            assert pol in ln.get_label() and f'{f:g} GHz' in ln.get_label()
            np.testing.assert_allclose(ln.get_xdata(),AZ,atol=1.e-10)
            vec.append(np.array(ln.get_ydata()))
        result.append(np.array(vec).T)
        fig.clear()
    level,angle=result
    return 2*10**(level/20)*np.exp(1j*np.deg2rad(angle))

def imaging(grid,r,pol,idx):
    p=list(grid.polarizations).index(pol)
    band=form_isar(grid,reconstruction='backprojection',aperture_mode='coherent',polarization_index=p,
              retain_complex=True,scene_half_extent_m=(.05,.05))[0][0]
    x,y=band['x_range'],band['y_range']
    contract=band['image_contract']
    assert contract['body_coordinate_frame']=='native_geometry_xy'
    actual=physical_coefficients(band['complex_image'],x,y,contract)
    expected=image(r,x,y,idx)
    check('ISAR '+pol,actual,expected,peak_only=True)
    i,j=np.unravel_index(abs(actual).argmax(),actual.shape)
    target=np.unravel_index(abs(expected).argmax(),expected.shape)
    print('ISAR',pol,'grid, location mm, physical phase at peak',
          actual.shape,1000*x[i],1000*y[j],np.angle(actual[i,j],deg=True))
    assert (i,j)==target and max(abs(np.array([x[i],y[j]])-CENTER))<=.004
    np.savez_compressed('image_'+pol+'.npz',actual=actual,expected=expected,x=x,y=y)

def native(name,n=48):
    stem=name+str(n)
    grid=RcsGrid.load(stem+'.grim')
    assert set(grid.polarizations)==set(POL)
    f=F if n==48 else [10.]
    for a,b in [(grid.azimuths,AZ),(grid.elevations,[0.]),(grid.frequencies,f)]:
        np.testing.assert_allclose(a,b,atol=1.e-12)
    assert grid.linear_quantity()=='sigma_2d' and grid.default_log_unit()=='dBke'
    solver=np.load(stem+'.npz')
    B=solver['B']
    allraw=field_amplitude(grid,stem+'.grim')
    z=raw(R[name])
    k=K
    if n==96:
        z=z[:,4:5]
        k=K[4:5]
    for j,pol in enumerate(POL):
        tag=stem+' '+pol
        p=list(grid.polarizations).index(pol)
        ref=z[:,:,j]
        check('solver '+tag,B[:,:,j],ref)
        np.testing.assert_allclose(solver['sigma'][:,:,j],abs(B[:,:,j])**2/(4*k),rtol=1.e-11)
        np.testing.assert_array_equal(allraw[:,0,:,p],B[:,:,j])
        seen=grid.rcs[:,0,:,p]*(2*np.sqrt(k))
        check('viewer '+tag,seen,ref)
        check('archive round trip '+tag,seen,B[:,:,j])
        if n==48:
            plotted=plots(grid,pol,name)
            check('plot '+tag,plotted,ref)
            check('plot round trip '+tag,plotted,B[:,:,j])
            if name=='large':
                imaging(grid,R[name],pol,j)
    if n==48 and name=='large':
        faults(B)

def assembly():
    path=make_delta_grim('small48.grim','large48.grim','change.grim')
    grid=RcsGrid.load(path)
    diff=raw(R['large'])-raw(R['small'])
    for p,pol in enumerate(POL):
        z=grid.rcs[:,0,:,list(grid.polarizations).index(pol)]*(2*np.sqrt(K))
        check('saved difference '+pol,z,diff[:,:,p])
    for tilt in TILT:
        t,n,d=frame(tilt)
        seg=np.stack((MID-L*t/2,MID+L*t/2))[None,:,:]
        items=[dict(delta=path,perimeter=seg,normal=n)]
        out=[sum_features(None,items,d,f) for f in F]
        # With the axis along +Z and zero roll, earth and vehicle axes coincide.
        az=np.round(np.rad2deg(np.arctan2(d[:,1],d[:,0])),11)
        el=np.round(np.rad2deg(np.arcsin(d[:,2])),11)
        radar=export_radar_grim(f'line{int(tilt)}.grim',bor_result=None,placements=items,frequencies_ghz=F,
                        azimuths_deg=np.unique(az),elevations_deg=np.unique(el),axis_el_deg=90.)
        saved=RcsGrid.load(radar)
        assert saved.linear_quantity()=='sigma_3d' and saved.default_log_unit()=='dBsm'
        assert set(saved.polarizations)=={'VV','HH','VH'}
        ia=np.abs(saved.azimuths[None,:]-az[:,None]).argmin(1)
        ie=np.abs(saved.elevations[None,:]-el[:,None]).argmin(1)
        np.testing.assert_allclose(saved.azimuths[ia],az)
        np.testing.assert_allclose(saved.elevations[ie],el,atol=1.e-10)
        target=line(tilt)
        for j,pol in enumerate(['VV','HH','VH']):
            p=list(saved.polarizations).index(pol)
            amp=np.stack([s['amp_'+pol.lower()] for s in out],axis=1)
            seen=saved.rcs[ia,ie,:,p]/np.sqrt(4*np.pi)
            tag=str(int(tilt))+' '+pol
            if tilt==0 and pol=='VH':
                ratio=max(abs(amp).max(),abs(seen).max())/abs(target).max()
                print('vertical line VH relative to peak',ratio)
                assert ratio<1.e-10
                continue
            check('line '+tag,amp,target[:,:,j])
            check('line exported '+tag,seen,target[:,:,j])
            check('line round trip '+tag,seen,amp)

if __name__=='__main__':
    checks()
    for n in (48,96):
        for name in ('large','small'):
            native(name,n)
    assembly()
    with open('metrics.csv','w') as target:
        out=csv.writer(target,lineterminator='\n')
        out.writerow(['stage','max_abs_db','max_abs_phase_deg','max_complex_field_pct_peak'])
        out.writerows(records)
