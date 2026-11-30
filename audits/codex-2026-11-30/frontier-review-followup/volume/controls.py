from pathlib import Path
import numpy as np
root=Path(__file__).resolve().parent/'inputs'
def save(name,vertices,kind,material):
    points=np.array(vertices)[::-1]
    data=[f'Title: {name}','Segment: control',f'properties: {kind} -20 0 {int(kind==3)} 0']
    data+=[' '.join(f'{x:.16g}' for x in [*a,*b]) for a,b in zip(points,np.roll(points,-1,axis=0))]
    data+=['IBCS_Resistances:','','Dielectrics:'] + material
    (root/(name+'.geo')).write_text('\n'.join(data)+'\n')
save('transparent',[[-.021,-.013],[.024,-.012],[.020,.016],[-.016,.018]],3,['1 1 0 1 0'])
for n in [32,64,128]:
    t=np.arange(n)*2*np.pi/n
    p=np.array([.009,-.004])+ .018*np.stack((np.cos(t),np.sin(t)),axis=1)
    save(f'cylinder{n}',p,2,[])
