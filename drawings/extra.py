"""Transform all otherwise unpaired valid bodies. Unit, mirror and origin shift at once."""
from cases import drawing
from zipfile import ZipFile,ZipInfo,ZIP_DEFLATED
import json,sys
def reflected(i):
    c,s=drawing(i)
    dx=.017 if c['mode']=='2d' else 0.
    lines=s.splitlines()
    start=4
    stop=lines.index('IBCS_Resistances:')-1
    flipped=[]
    for line in reversed(lines[start:stop]):
        x,y,X,Y=map(float,line.split())
        flipped.append('%.17g %.17g %.17g %.17g'%((X+dx)/.0254,(-Y-.023)/.0254,(x+dx)/.0254,(-y-.023)/.0254))
    return c['file'],'\n'.join(lines[:start]+flipped+lines[stop:])+'\n'
def compare():
    from identities import relative
    import numpy as np
    base={d['id']:d for d in map(json.loads,open('results.jsonl'))}
    def vals(d,pol):
        real,imag=d[pol]
        return np.array(real)+1j*np.array(imag)
    print('id,mode,pol,relative_error')
    for d in map(json.loads,open('extra.jsonl')):
        i=d['id']
        c,_=drawing(i)
        assert d['stage']==base[i]['stage']=='solved',d
        for pol in ('VV','HH'):
            orig=vals(base[i],pol)
            angle=np.deg2rad(np.arange(len(orig))*15)
            if c['mode']=='bor':
                dot=-.023*np.cos(angle)
                mirrored=orig[::-1]
            else:
                dot=.017*np.cos(angle)-.023*np.sin(angle)
                mirrored=orig[-np.arange(len(orig))]
            err=relative(vals(d,pol),mirrored*np.exp(4j*np.pi*dot/.299792458))
            print(i,c['mode'],pol,err,sep=',')
if __name__=='__main__':
    if 'generate' in sys.argv:
        with ZipFile('extra.zip','w') as z:
            for i in range(43,115):
                name,s=reflected(i)
                z.writestr(ZipInfo(name),s,compress_type=ZIP_DEFLATED)
    else:compare()
