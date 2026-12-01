"""Three asymmetrical straight-edge contours, in metres. Points below are mm, CCW."""
from pathlib import Path
bodies=[
 (3,1,[(-57,-18),(-40,-29),(-6,-23),(14,-7),(9,5),(-13,5),(-21,21),(-50,16)]),
 (2,0,[(12,-35),(37,-29),(29,-3),(18,4),(21,-12)]),
 (3,2,[(34,9),(54,7),(63,24),(39,32),(28,25)])]
def geometry(density,graded_layers=0):
    lines=['Title: asymmetric magnetic shoulder, a detached PEC plate, and a dissimilar inclusion']
    for i,(kind,pos,points) in enumerate(bodies):
        p=points[::-1]
        lines += [f'Segment: boundary{i} {kind}',f'properties: {kind} {1 if graded_layers else -density} 0 {pos} 0']
        for a,b in zip(p,p[1:]+p[:1]):
            if not graded_layers:
                lines.append(' '.join(format(x*.001,'.12g') for x in (*a,*b)))
                continue
            import math
            index={0:1.,1:abs(((3.1-.14j)*(1.16-.035j))**.5),2:abs(((1.85-.075j)*(1.04-.018j))**.5)}[pos]
            length=math.dist(a,b)*.001
            n=math.ceil(length*7.3e9/(299792458.)*density*index) if graded_layers else 1
            ts=set(i/n for i in range(n+1))
            for layer in range(1,graded_layers+1):
                v=2**(-layer)/n;ts.update([v,1-v])
            t=sorted(ts)
            def point(u):return [(av+(bv-av)*u)*.001 for av,bv in zip(a,b)]
            for lo,hi in zip(t,t[1:]):lines.append(' '.join(format(x,'.16g') for x in (*point(lo),*point(hi))))
    lines+=['IBCS_Resistances:','','Dielectrics:','1 3.1 -0.14 1.16 -0.035','2 1.85 -0.075 1.04 -0.018']
    return '\n'.join(lines)+'\n'
if __name__=='__main__':
    for d in (48,18,24):Path(f'offset-{d}.geo').write_text(geometry(d))
