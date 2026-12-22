"""G2D-0057 process-local overlay. Baselines and sources in sibling folders."""
from pathlib import Path
import sys,os,json
D=Path(__file__).resolve().parent
sys.path.insert(0,str(D.parent/'exp'))
import run,cached
from run import h,trial,candidates,np
def vary(mode):
    cross=h.cross_approximation
    orig=h._fit_scales
    def fit(rows,columns,shape,tolerance,*args,**kw):
        f={'half':.5,'fourth':.25,'both':.5}.get(mode,1.)
        g={'svd':.25,'both':.5}.get(mode,1.)
        if f!=1. or g!=1.:
            tolerance=[t*f for t in tolerance]
            kw['svd_fraction']*=g/f
        ans=cross(rows,columns,shape,tolerance,*args,**kw)
        return ans
    if mode in ('half','fourth','both','svd'):h.cross_approximation=fit
    elif mode=='flux':os.environ['GHOST_2D_DIRECT_FLUX']='1'
    elif mode in ('col','pow','balanced'):
        def scales(target):
            import layers
            a,b=orig(target)
            if not layers.nested(target):return a,b
            x,y=target.compression_rows,target.compression_columns
            return x*(a/x)**(4./3 if mode in ('pow','balanced') else 1.),y*(b/y)**(1.5 if mode in ('col','balanced') else 1.)
        h._fit_scales=scales
    else:assert mode=='old'
def main(key,mode,tag,rep=0,threads=1):
    rep,threads=int(rep),int(threads)
    run.root=D
    if mode in ('dense','base','weighted'):
        run.run(key,mode,tag,rep,threads)
        return
    setup=cached.install
    def install():
        setup()
        vary(mode)
    cached.install=install
    run.run(key,'cached',tag,rep,threads)
    p=D/'work'/key/(tag+'.json')
    meta=json.loads(p.read_bytes())
    meta['arm']=mode
    p.write_text(json.dumps(meta,allow_nan=False)+'\n')
if __name__=='__main__':main(*sys.argv[1:])
