"""t29.py TREE: how much skin separate fins leave on the outline with flush roots, and what is taken out then"""
from bod import *
import math
L,R=1.6,.1; H=1.2; nose=ogive(L,R,.4); front=[*nose,(0,H)]; back=[(0,H),(R,H),(R,0),(0,0)]
T=np.concatenate([rev(front,36,3),rev(back,40,5)]+[fin(R,20+90*i,.05,.25,.12,.006,.25,0.,0.) for i in range(4)]); b=rb.find_round_body(MeshShape(T).triangles); print(TREE,'nose + tube + 4 fins of their own with roots flush on the skin: taken out',len(b.drawn),'of',len(T),'radius',b.outline[:,0].max().round(4))
