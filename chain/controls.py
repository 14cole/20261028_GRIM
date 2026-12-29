"""Stress the line and image normalizations and corrupt only an isolated archive copy."""
from exact import *
from verify import check,plots
from solve import drawing
from GRIM_Backend.datasets.api import RcsGrid
from ghost_backend.geometry.io import build_geometry_snapshot,parse_geometry
from ghost_backend.twod.solver import solve_monostatic_rcs_2d_certified
from ghost_backend.execution.options import automatic_options
from pathlib import Path
from tempfile import TemporaryDirectory

def alternate_units():
    rows=drawing('large',48).splitlines()
    for j in range(3,51):
        rows[j]=' '.join('%.17g'%(float(v)/.0254) for v in rows[j].split())
    snapshot=build_geometry_snapshot(*parse_geometry('\n'.join(rows)+'\n'))
    o=dict(automatic_options(),assembly_threads=1,blas_threads=1)
    ans=solve_monostatic_rcs_2d_certified(snapshot,[10.],AZ.tolist(),geometry_units='inches',execution_options=o)
    assert ans['metadata']['mesh_convergence_certified']
    stored=np.load('large48.npz')['B'][:,4]
    for j,pol in enumerate(POL):
        seen=np.array([complex(r['rcs_amp_real'],r['rcs_amp_imag']) for r in ans['co_solved_samples'][pol]])
        check('inches '+pol,seen,stored[:,j])

def damaged():
    with TemporaryDirectory(dir='.') as folder:
        file=Path(folder)/'damaged.grim'
        with np.load('large48.grim',allow_pickle=False) as data:
            copy={k:data[k].copy() for k in data.files}
        copy['rcs_complex']*=np.exp(3j*np.pi/180.)
        with file.open('wb') as dest:
            np.savez_compressed(dest,**copy)
        g=RcsGrid.load(str(file))
        result=plots(g,'HH','damaged')
        try:
            check('damaged plot',result,raw(R['large'])[:,:,0])
        except AssertionError:
            print('caught 3 degree archive phase shift')
        else:
            raise AssertionError('damaged file passed')

def controls():
    # At full-turn focus the translation phase cancels at all frequencies.
    for p in range(2):
        first=raw(R['large'],az=[0.])[0,:,p]*np.exp(-2j*K*CENTER[0])/(2*np.sqrt(K))
        avg=np.average(first,weights=np.hanning(len(F)))
        focused=image(R['large'],[CENTER[0]],[CENTER[1]],p).item()
        print(POL[p],'target-center sum error',abs(focused-avg))
        assert abs(focused-avg)<1.e-14
    # The vertical line has a closed-form factor and the rotated line is related
    # by a real orthogonal congruence preserving the trace after dephasing.
    delta=raw(R['large'],az=CUT)-raw(R['small'],az=CUT)
    norm=(delta[:,:,1]-delta[:,:,0])*L/(4*np.pi)
    for t in TILT:
        a=line(t)
        d=frame(t)[2]
        unphased=(a[:,:,0]+a[:,:,1])*np.exp(-2j*np.outer(d@MID,K))
        print(t,'trace error',np.max(abs(unphased-norm)))
        assert np.max(abs(unphased-norm))<1.e-14
    # Repeat the small-radius TM check using the leading logarithmic Green term.
    for r in [1.e-5,1.e-6,1.e-7]:
        leading=4j/(1.-2j/np.pi*(np.log(K*r/2.)+np.euler_gamma))
        trial=raw(r,az=[0.])[0,:,0]*np.exp(-2j*K*CENTER[0])
        print('TM small-radius limit',r,np.max(abs(trial/leading-1)))
    assert np.max(abs(trial/leading-1))<1.e-6

if __name__=='__main__':
    controls()
    alternate_units()
    damaged()
