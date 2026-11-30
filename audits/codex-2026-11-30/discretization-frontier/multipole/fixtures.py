"""Generate inscribed polygons. All dimensions in metres, clockwise exterior contours."""
from pathlib import Path
import numpy as np

def geometry(name, sides):
    gap = {'close': 0.00025, 'touch': 0.00002}.get(name, 0.010)
    c1 = np.array([-.021,.006])
    c2 = c1 + (.012+.009+gap)*np.array([.8,.6])
    media = {1: (3.2-.14j,1.15-.03j), 2: (7.0-.18j,1.05-.02j)}
    if name == 'contrast': media[1] = (25-.05j,1.0+0j)
    if name == 'pec': ring=[('metal',c1,.012,2,0)]
    elif name == 'dielectric': ring=[('diel',c2,.009,3,1)]
    elif name == 'coated': ring=[('coat',c2,.009,3,1),('core',c2,.006,4,1)]
    else:
        ring=[('metal',c1,.012,2,0), ('diel',c2,.009,3,1)]
        if name == 'trimer':
            ring.extend([('outer3',np.array([.019,-.007]),.011,3,2), ('core3',np.array([.019,-.007]),.006,4,2)])
    if name.startswith('array'):
        size=int(name[5:])
        ring=[]
        for y in range(size):
            for x in range(size):
                j=size*y+x
                center=np.array([.039*x+.0017*np.sin(j+1),.036*y+.002*np.cos(1.3*j)])
                is_pec=(x+2*y)%3==0
                ring.append((f'disk-{x}-{y}',center,.0085+.0015*np.sin(1.7*j),2 if is_pec else 3,0 if is_pec else 1))
    lines = ['Title: circular-cylinder investigation '+name]
    used=set()
    for label,center,rad,kind,mat in ring:
        # A nonzero angle avoids alignment with Cartesian axes.
        t=.137 - 2*np.pi*np.arange(sides)/sides
        if name=='dent' and label=='metal':
            rr=rad*np.ones(sides);rr[3]*=.88
        else: rr=rad
        pts=center+np.column_stack([rr*np.cos(t),rr*np.sin(t)])
        lines.extend(['Segment: '+label, f'properties: {kind} 1 0 {mat} 0'])
        for a,b in zip(pts,np.roll(pts,-1,axis=0)):
            lines.append(' '.join(f'{v:.17g}' for v in (*a,*b)))
        if mat: used.add(mat)
    lines.extend(['ibcs:','dielectrics:'])
    for mat in sorted(used):
        e,u=media[mat]
        lines.append(f'{mat} {e.real} {e.imag} {u.real} {u.imag}')
    return '\n'.join(lines)+'\n'

if __name__=='__main__':
    out=Path('fixtures');out.mkdir(exist_ok=True)
    for name,ns in {'ordinary':[8,16,32,64,128,256], 'close':[64,128,256], 'touch':[128], 'contrast':[128], 'trimer':[64,128], 'pec':[128], 'dielectric':[128], 'coated':[128],'dent':[64],'array3':[32,64],'array4':[64]}.items():
        for n in ns: (out/f'{name}-{n}.geo').write_text(geometry(name,n))
