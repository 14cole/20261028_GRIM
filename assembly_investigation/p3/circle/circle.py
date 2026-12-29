"""Translation and polarization through GHOST 2-D, Assembly and Plotting."""
from pathlib import Path
import sys, tempfile, csv
import numpy as np
sys.path.insert(0,str(Path(__file__).resolve().parents[2]/'p1'))
from fixed import write,Vehicle,_load_grim
from GRIM_Backend.tests.test_assembly_features import write_stl
from GRIM_Backend.datasets.grid import RcsGrid
from GRIM_Backend.plotting.engineering_tools import dataset_cut
from ghost_backend.geometry.io import build_geometry_snapshot, parse_geometry
from ghost_backend.io.grim import export_result_to_grim
from ghost_backend.twod.solver import solve_monostatic_rcs_2d

F=2.
K=2*np.pi*F*1e9/299792458.
OFFSET=.021
AZ=np.arange(0.,181.,5.)
L=.0254

def circle(root,n,y,x=0.):
    t=-2*np.pi*np.arange(n)/n
    a=np.c_[x+.0762*np.cos(t),y+.0762*np.sin(t)]
    lines=[' '.join(f'{v:.14g}' for v in (*i,*j)) for i,j in zip(a,np.roll(a,-1,axis=0))]
    g=build_geometry_snapshot(*parse_geometry('\n'.join([
        'Title: PEC','Segment: metal','properties: 2 1 0 0 0',*lines,'IBCS_Resistances:','','Dielectrics:',''])))
    result=solve_monostatic_rcs_2d(g,[F],AZ.tolist(),geometry_units='meters')
    path=export_result_to_grim(result,str(root/f'circle{n}_{y}_{x}.grim'))[0]
    return path,_load_grim(str(path))['_amp'][:,0,0]

def plot_fields(path):
    grid=RcsGrid.load(str(path))
    poles=[dataset_cut(grid,'azimuth',polarization=pol) for pol in ['VV','HH']]
    return np.stack([p.field for p in poles],axis=1)

def assembled(root,p,m):
    mesh=root/'flat.stl'
    write_stl(mesh,np.array([[[-3.,0.,-3.],[0.,0.,3.],[3.,0.,-3.]]]))
    csvpath=root/'line.csv'
    csvpath.write_text('x,y,z,nx,ny,nz\n0,0,-0.5,0,1,0\n0,0,0.5,0,1,0\n')
    body=write(root/'base.grim',[F],AZ,np.zeros((1,2,len(AZ)),complex))
    car=Vehicle(body,mesh,shadow=False)
    car.add_line(p,csvpath,without_gap=m)
    return plot_fields(car.build(root/'built.grim').output_path)

def exact(limit):
    from scipy.special import jv,hankel2,jvp,h2vp
    n=np.arange(-limit,limit+1)
    u=K*.0762
    return np.array([4j*np.sum((-1.)**n*a(n,u)/h(n,u))
                     for a,h in [(jvp,h2vp),(jv,hankel2)]])

def mapped(difference):
    return difference[::-1,::-1]*[-1,1]*L/np.sqrt(4*np.pi)

def main(root):
    from matplotlib import pyplot as plt
    expected=exact(40)
    np.testing.assert_allclose(exact(20),expected,atol=1e-12,rtol=1e-13)
    a=np.radians(AZ)
    fig,axs=plt.subplots(1,2,figsize=(10,3.5))
    with open('circle.csv','w',newline='') as output:
        w=csv.writer(output)
        w.writerow(('GHz,dx_m,dy_m,az_deg,el_deg,pol,ref_dBsm,down_dB,error_dB,phase_error_deg,'
                    'coarse_minus_fine_dB,translation_phase_error_deg,assembly_map_error_m').split(','))
        for n in [64,128]:
            m,b=circle(root,n,0.)
            np.testing.assert_allclose(plot_fields(m),b/np.sqrt(4*K),atol=1e-12)
            for x in [0.,.009]:
                p,c=circle(root,n,OFFSET,x)
                np.testing.assert_allclose(plot_fields(p),c/np.sqrt(4*K),atol=1e-12)
                actual=assembled(root,p,m)
                np.testing.assert_allclose(actual,mapped(c-b),atol=1e-12)
                phase=2*K*(x*np.cos(a)+OFFSET*np.sin(a))
                translation=np.exp(1j*phase)[:,None]
                phase_err=np.angle(c/b/translation,deg=True)
                reference=mapped((translation-1)*expected)
                valid=abs(reference)>1e-10
                print(n,x,'shift phase deg max',abs(phase_err).max(),'assembly max m',
                      abs(actual-mapped(c-b)).max(),'max error dB',
                      abs(20*np.log10(abs(actual[valid]/reference[valid]))).max(),flush=True)
                if n==64:
                    if x==0.: base=actual
                    else: skew=actual
                    continue
                coarse=base if x==0. else skew
                peak=abs(reference).max(axis=0)
                for i,j in np.ndindex(reference.shape):
                    y,z,r=actual[i,j],coarse[i,j],reference[i,j]
                    vals=([20*np.log10(abs(r)),20*np.log10(peak[j]/abs(r)),
                           20*np.log10(abs(y/r)),np.angle(y/r,deg=True),20*np.log10(abs(z/y))]
                          if valid[i,j] else ['-inf','inf','','',''])
                    w.writerow([F,x,OFFSET,AZ[i],0.,['VV','HH'][j],*vals,
                                phase_err[::-1,::-1][i,j],abs(y-mapped(c-b)[i,j])])
                if x:
                    for j,pol in enumerate(['VV','HH']):
                        axs[0].plot(AZ,20*np.log10(abs(actual[:,j]/reference[:,j])),label=pol)
                        axs[1].plot(AZ,np.angle(actual[:,j]/reference[:,j],deg=True),label=pol)
    for ax,label in zip(axs,['Level error (dB)','Phase error (degrees)']):
        ax.set(xlabel='Assembly azimuth (degrees)',ylabel=label)
        ax.legend(frameon=False)
        ax.grid(alpha=.25)
    fig.suptitle('PEC circle displacement  •  2 GHz, elevation 0°, cut offset (9, 21) mm')
    fig.tight_layout()
    fig.savefig('circle.png',dpi=130)
    plt.close(fig)
if __name__=='__main__':
    with tempfile.TemporaryDirectory() as folder:
        main(Path(folder))
