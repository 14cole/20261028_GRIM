"""Isolate the angular and meridian errors of the resonant annular slot."""
from argparse import ArgumentParser
from dataclasses import replace
from itertools import product
from unittest.mock import patch

import numpy as np
from fullwave import cyclic
from . import groove


VARIANTS = {
    # Change the source rule or the magnetic fraction with no extra nodes.
    'electric':dict(share=0.),
    'partial':dict(share=.002),
    'strong':dict(share=.05),
    'filaments':dict(near_tolerance=.0001),
    'mirror':dict(mirror_rings=True),
    'edge-grade':dict(grading=.22),
    'shorter':dict(minimum=10000),
    'quarter':{},'half':{},'single':{},'aligned':{},'paired':{},'shifted':{},
    'fixed':{},'double':{},'grading':{},'depth':{},'bottom':{},'even':{},
    'smooth-grade':dict(smooth_rings=True),
    'smooth-half':dict(smooth_rings=True),
    'smooth-double':dict(smooth_rings=True),
    'smooth-depth':dict(smooth_rings=True),
    'mirrored-grade':dict(mirror_rings=True),
    'fine-grade':dict(smooth_rings=True,quality='fine'),
    'fine-depth':dict(smooth_rings=True,quality='fine'),
    'fine-quarter':dict(smooth_rings=True,quality='fine'),
}
ADDITIONAL = {'quarter':'quarter','half':'half','single':'single','fixed':'fixed',
              'aligned':'aligned','paired':'paired','shifted':'shifted',
              'double':'double','grading':'grading','depth':'depth','even':'even',
              'bottom':'bottom','smooth-grade':'grading','smooth-half':'half',
              'smooth-depth':'depth','smooth-double':'double',
              'mirrored-grade':'grading','fine-grade':'grading',
              'fine-depth':'depth','fine-quarter':'quarter'}


def cut(g,h,width,style):
    """This pilot knows the exact position of the slot.

    Split every incident strip starting at an aperture endpoint. Leave
    the lower meridian and the back of the cylinder unchanged.
    """
    top = np.max(g.points[:,1])
    gap = width*.001
    radius = .035
    ends = np.array([radius-.5*gap,radius+.5*gap])
    outer = np.max(g.points[:,0])
    nodes = g.points.tolist()
    pieces = []
    for i,j,block in g.strips:
        def mouth(k):
            r,z = g.points[k]
            return abs(z-top)<1.e-9 and np.min(abs(r-ends))<1.e-9
        def corner(k):
            r,z = g.points[k]
            return abs(z-(top-.06))<1.e-9 and np.min(abs(r-ends))<1.e-9
        if mouth(j):
            i,j = j,i
        if not mouth(i):
            if style=='bottom' and corner(i) and corner(j):
                m = len(nodes)
                nodes.append((.5*(g.points[i]+g.points[j])).tolist())
                pieces.extend(((i,m,block),(m,j,block)))
            else:
                pieces.append((i,j,block))
            continue
        start = g.points[i]
        d = g.points[j]-start
        length = np.linalg.norm(d)
        wall = abs(d[0])<1.e-9
        if style=='shifted' and wall and start[0]>radius:
            pieces.append((j,i,block))
            continue
        split = []
        if style in ('quarter','half','single','paired','fixed'):
            s = {'half':.5,'quarter':.25,'single':1.,'paired':.5,'fixed':.5}[style]
            split = [s*(.25*h if style=='fixed' else gap)]
            if style=='paired':
                split.append(1.5*gap)
        if style in ('grading','depth','bottom','double'):
            step = .25*gap
            distance = step
            while distance<min(.45*length,h*1.8) and step<h*.72:
                split.append(distance)
                step *= 1.8
                distance += step
        if wall and style in ('even','depth','double'):
            inc = 2.*gap if style=='depth' else gap
            a = split[-1] if split else 0.
            count = max(1,int(np.ceil((length-a)/min(h,inc))))
            if count>80:
                raise ValueError('More than 80 axial steps in the experiment')
            split.extend(np.linspace(a,length,count+1)[1:-1])
        line = [i]
        for x in split:
            if x<.9*length:
                line.append(len(nodes))
                nodes.append((start+(x/length)*d).tolist())
        line.append(j)
        pieces += [(a,b,block) for a,b in zip(line,line[1:])]
    assert max(p[0] for p in nodes)==outer
    return replace(g,points=np.asarray(nodes),strips=pieces)


def run(mode,width,ghz,plan):
    original = cyclic.ring_mesh
    def build(g,h,grading,cancel,**options):
        if mode in ADDITIONAL:
            g = cut(g,h,width,ADDITIONAL[mode])
        return original(g,h,grading,cancel,**options)
    with patch.object(cyclic,'ring_mesh',build),patch.dict(groove.MODES,VARIANTS):
        groove.run(mode,width,ghz,plan)


if __name__=='__main__':
    p = ArgumentParser()
    p.add_argument('modes',nargs='+',choices=list(VARIANTS))
    p.add_argument('--ghz',nargs='+',type=float,default=[1.2])
    p.add_argument('--width',nargs='+',type=float,default=[2.])
    p.add_argument('--plan',action='store_true')
    args = p.parse_args()
    for case in product(args.modes,args.width,args.ghz):
        run(*case,args.plan)
