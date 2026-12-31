"""Independent optical theorem and passivity checks, using fixed-transmitter sweeps."""
import argparse
from time import perf_counter
import numpy as np

from fullwave import solve
from fullwave.materials import C0
from orchestration.checks.full_wave import bodies
from .metrics import report
from .test_regions import divided_box


def subject(name):
    t = bodies.ball_mesh(.083,2)
    if name=='sphere':
        return t,{},False
    if name=='can':
        return bodies.turned([(0.,.12),(.07,.12),(.07,-.12),(0.,-.12)],36),{},False
    if name in ('sheet','resistive'):
        a = bodies.box([-.09,-.11,-.002],[.09,.11,.002])[[5,11]]
        a[:, :, [0,2]] = a[:, :, [2,0]]
        return a,dict(blocks={'*':dict(sheet=[0. if name=='sheet' else 110.,20.])}),name=='resistive'
    if name in ('aperture','film','film_loss'):
        tags = (t.mean(1)[:,0]<0.).astype(int)
        specs = dict(clear=dict(minus='d',plus='air'),back=dict(minus='d',plus='air',
                     sheet={'aperture':0.,'film':130j,'film_loss':160+130j}[name]))
        return ((t,tags,tuple(specs)),dict(blocks=specs,materials=dict(d=dict(eps=2.1,mu=1.04))),
                name=='film_loss')
    if name=='joint':
        t,b,spec = divided_box()
        names = ('left','right','contact')
        mats = dict(left=dict(eps=1.8,mu=1.4),right=dict(eps=2.2))
        return (t,b,names),dict(blocks=dict(zip(names,spec)),materials=mats),False
    if name in ('coupled','coupled_loss'):
        t,b,_ = divided_box()
        tags = dict(left=dict(minus='pec',plus='air'),right=dict(minus='d',plus='air'),
                    cut=dict(minus='pec',plus='d'))
        loss = -.08j if name=='coupled_loss' else 0.
        mats = dict(d=dict(eps=dict(diagonal=[1.55+loss,1.72+loss,1.92+loss]),
                           mu=dict(axis='x',at_m=[0.,.1],values=[1.,1.23])))
        return (t,b,tuple(tags)),dict(blocks=tags,materials=mats),bool(loss)
    if name in ('step','step_loss'):
        t,b,_ = divided_box()
        t = t[:-2]
        b = np.where(t.mean(1)[:,2]>.049,b[:-2]+1,0)
        stacks = dict(base=[],thick=[('a',.01),('b',.02)],thin=[('c',.02)])
        specs = {key:dict(minus='pec',plus='air',layers=[
                    dict(material=m,thickness_m=h) for m,h in value]) for key,value in stacks.items()}
        loss = -.25j if name=='step_loss' else 0.
        mats = dict(a=dict(eps=2.2+loss),b=dict(eps=2.8,mu=1.1+loss),c=dict(eps=1.9+loss))
        return (t,b,tuple(specs)),dict(blocks=specs,materials=mats),bool(loss)
    spec = dict(minus='pec',plus='air')
    media = {}
    if name in ('loaded','reactive','hard'):
        spec['impedance'] = dict(loaded=[120.,40.],reactive=[0.,50.],hard=[0.,260.])[name]
    else:
        if name=='layer':
            spec['layers'] = [dict(material='inside',thickness_m=.015)]
        else:
            spec['minus'] = 'inside'
        media['inside'] = dict(eps=([2.3,-.08] if name=='loss' else 2.3),mu=1.12)
        if name=='tensor':
            media['inside']['eps'] = dict(diagonal=[2.,1.9,2.3])
    return t,dict(materials=media,blocks={'*':spec}),name in ('loaded','loss')


def balance(name,minimum=480,ghz=.69,order=13,**kwargs):
    """Return m² cross sections for independent V and H illumination."""
    t,args,dissipative = subject(name)
    tx = (0.,0.)
    k = 2*np.pi*1.e9*ghz/C0
    if order%2==0:
        raise ValueError("Use an odd quadrature order to include the forward direction")
    # Periodic trapezoidal azimuth, Gauss-Legendre in sin(elevation).
    az = np.arange(2*order+2)*360/(2*order+2)
    sine,w = np.polynomial.legendre.leggauss(order)
    el = np.rad2deg(np.arcsin(sine))
    options = dict(minimum=minimum,**kwargs)
    if name=='tensor':
        options.update(volume_cells=10,volume_extrapolate=False)
    if name in ('coupled','coupled_loss'):
        options.setdefault('volume_cells',8)
        options['volume_extrapolate'] = False
    result = solve(t,[ghz],az,el,transmitter=tx,options=options,progress=None,**args)
    f = result.field[:,:,0]
    # At the antipode V is unchanged and H reverses sign in GRIM's convention.
    forward = f[len(az)//2,order//2,:2]*[1.,-1.]
    extinction = -4*np.pi/k*forward.imag
    intensity = abs(f[:,:,:2])**2+abs(f[:,:,[3,2]])**2
    scattered = 2*np.pi*np.einsum('j,ijp->p',w,intensity)/len(az)
    loss = extinction-scattered
    fraction = loss/np.maximum(abs(extinction),1.e-100)
    d = result.diagnostics[0]
    return dict(name=name,ghz=ghz,minimum=minimum,dof=d['dof'],options=options,lossy=dissipative,
                order=order,extinction_m2=extinction.tolist(),scattered_m2=scattered.tolist(),
                absorption_m2=loss.tolist(),residual_fraction=fraction.tolist(),
                violation=float(np.maximum(0.,-fraction).max() if dissipative else abs(fraction).max()),
                linear_residual=d['relative_residual'],interior=d.get('interior',{}).get('max_field'),
                warnings=d['alerts'])


if __name__=='__main__':
    p = argparse.ArgumentParser()
    p.add_argument('--minimum',type=int,default=480)
    p.add_argument('--ghz',type=float,default=.69)
    p.add_argument('--order',type=int,default=13)
    p.add_argument('--threads',type=int,default=4)
    p.add_argument('--volume-cells',type=int)
    p.add_argument('--initial-contacts',action='store_true')
    p.add_argument('--names',nargs='+',default=['sphere','can','sheet','resistive','loaded','reactive',
                                               'hard','solid','loss','layer','joint','tensor'])
    a = p.parse_args()
    for name in a.names:
        start = perf_counter()
        options = {} if a.volume_cells is None else dict(volume_cells=a.volume_cells)
        if a.initial_contacts:
            from .hybrid_stages import variant
            with variant('slab'):
                result = balance(name,a.minimum,a.ghz,a.order,threads=a.threads,**options)
        else:
            result = balance(name,a.minimum,a.ghz,a.order,threads=a.threads,**options)
        report('energy',start,**result)
