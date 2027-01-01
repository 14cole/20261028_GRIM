"""Profile the CAD readers on four encodings of one gridded surface."""
from argparse import ArgumentParser
from pathlib import Path
import hashlib
import json
from time import perf_counter,process_time

import numpy as np

from fullwave import read_surface_blocks
from .metrics import report


BASE = Path('scratch/reader')
PATHS = {'binary':'part.stl','ascii':'text.stl','indexed':'indexed.facet','parts':'pieces.fac'}


def signature(t,b,names):
    result = hashlib.sha256()
    result.update(np.ascontiguousarray(t,'<f8'))
    result.update(np.ascontiguousarray(b,'<i8'))
    result.update(json.dumps(names).encode('ascii'))
    return result.hexdigest()


def prepare(n=256):
    BASE.mkdir(parents=True,exist_ok=True)
    # XYZ in millimeters. Use integers representable in both STL formats.
    y,x = np.mgrid[:n+1,:n+1]
    vertices = np.column_stack([x.ravel(),y.ravel(),(x//32+y//24).ravel()])
    start = (x+y*(n+1))[:-1,:-1].reshape(-1,1)
    quads = start+[0,1,n+2,n+1]
    material = (y[:-1,:-1].ravel()>=n//2).astype(int)
    triangles = vertices[quads[:,[[0,1,2],[0,2,3]]]].reshape(-1,3,3)
    binary = np.zeros(len(triangles),dtype=[('normal','<f4',3),('v','<f4',(3,3)),('flags','<u2')])
    binary['v'] = triangles
    with (BASE/PATHS['binary']).open('wb') as out:
        out.write(bytes(80)+len(triangles).to_bytes(4,'little'))
        binary.tofile(out)
    with (BASE/PATHS['ascii']).open('w',encoding='ascii',newline='\n') as out:
        out.write('solid plate\n')
        pattern = 'facet normal 0 0 1\nouter loop\n'+3*'vertex %d %d %d\n'+'endloop\nendfacet\n'
        for t in triangles:
            out.write(pattern%tuple(t.ravel()))
        out.write('endsolid plate\n')
    with (BASE/PATHS['indexed']).open('w',encoding='ascii',newline='\n') as out:
        out.write(f'{len(vertices)} {len(quads)}\n')
        for i,v in enumerate(vertices):
            out.write('%d %d %d %d\n'%(i,*v))
        for i,q in enumerate(quads):
            out.write('%d %d %d %d %d\n'%(i,*q))
    with (BASE/PATHS['parts']).open('w',encoding='ascii',newline='\n') as out:
        out.write(f'FACET FILE\n1\nplate\n0\n{len(vertices)}\n')
        for v in vertices:
            out.write('%d %d %d\n'%tuple(v))
        out.write(f'1\nface\n{len(quads)} 4\n')
        for q,m in zip(quads+1,material):
            out.write('%d %d %d %d %d\n'%(*q,3+2*m))
    hashes = {key:signature(triangles,np.repeat(material,2),('Material 3','Material 5'))
              if key=='parts' else signature(triangles,np.zeros(len(triangles)),('',))
              for key in PATHS}
    (BASE/'expected.json').write_text(json.dumps(hashes),encoding='ascii')


def run(kind,tag,trial):
    expected = json.loads((BASE/'expected.json').read_text())[kind]
    path = BASE/PATHS[kind]
    count = 0
    kw = {}
    if tag!='before':
        def asked():
            nonlocal count
            count += 1
            return False
        kw['cancel'] = asked
    start,cpu = perf_counter(),process_time()
    t,b,names = read_surface_blocks(path,**kw)
    wall,ticks = perf_counter()-start,process_time()-cpu
    assert t.shape==(131072,3,3) and len(b)==len(t)
    key = signature(t,b,names)
    assert expected==key
    report('reader',start,source=tag,trial=trial,format=kind,file_bytes=path.stat().st_size,
           triangles=len(t),names=names,sha256=key,elapsed=wall,ticks=ticks,polls=count)


if __name__=='__main__':
    p = ArgumentParser(description=__doc__)
    p.add_argument('kind',choices=['prepare',*PATHS])
    p.add_argument('tag',nargs='?',choices=['before','poll','bulk'])
    p.add_argument('--trial',type=int,default=1)
    a = p.parse_args()
    if a.kind=='prepare':
        prepare()
    else:
        if not a.tag:
            p.error('Specify the reader version')
        run(**vars(a))
