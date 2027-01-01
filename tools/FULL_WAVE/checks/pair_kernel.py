"""Build experiments against this branch's earlier common integration kernel.

The dispatcher changes only the real free-space far triangle batch.
Keep the reference and the alternatives in one local developer library.
"""
import ctypes as ct
from pathlib import Path
import subprocess
import sys

from fullwave.native import library,I


PIN = 'd2628ab20d6528a56ebc542358f8e6efd5b55eec'
BASE = PIN+':tools/FULL_WAVE/native/'
NAMES = ('original','fixed','signed','divide','newton','joint')


def read(name):
    return subprocess.check_output(['git','show',BASE+name],text=True)


def replace(s,source,dest):
    if s.count(source)!=1:
        raise ValueError("Unexpected kernel source at "+PIN)
    return s.replace(source,dest)


def specialize(data,kind,dual):
    d = replace(data,'int gradient=op->both || op->share>0.;','int gradient=1;')
    d = d.replace('op->both',str(int(dual)))
    if kind in ('divide','newton','joint'):
        start = 'W radius=VSQRT(radius2);'
        single = 'W radius=VSQRT(radius2),inv_r=1./radius;'
        if kind=='divide':
            d = replace(d,start,single)
        else:
            d = replace(d,start,"""
#if LANES==8
            W inv_r=_mm512_rsqrt14_pd(radius2);
            for(int k=0;k<2;k++){
                W residual=VFMA(-radius2*inv_r,inv_r,SET1(1.));
                inv_r=VFMA(.5*inv_r,residual,inv_r);
            }
            W radius=radius2*inv_r;
#else
            """+single+"""
#endif""")
        d = replace(d,'W f=weight/radius;','W f=weight*inv_r;')
        d = replace(d,'W inv=-1./radius2;','W inv=-inv_r*inv_r;')
    if kind in ('signed','joint'):
        d = replace(d,'if(!je && !jm)continue;',"""
        (void)c;
        if(!je && !jm)continue;
        int erow=op->rmap[row],mrow=jm?op->rmap[row+shift]:0;
        z *et=je ? out+(size_t)(abs(erow)-1)*width : NULL;
        z *mt=jm ? out+(size_t)(abs(mrow)-1)*width : NULL;""")
        d = replace(d,'scatter(out,width,r,row,c,3*cols[l]+q,re[l]+I*im[l]);',
                    'deposit(et,erow,op->cmap[3*cols[l]+q],re[l],im[l]);')
        p = d.index('                    z k=c2[0][l]')
        q = d.index('\n                }',p)
        d = d[:p]+"""                    int eidx=op->cmap[j],midx=op->cmap[j+shift];
                    if(je){
                        deposit(et,erow,eidx,re[l],im[l]);
                        deposit(et,erow,midx,c2[0][l],c2[1][l]);
                    }
                    if(jm){
                        deposit(mt,mrow,eidx,c2[0][l],c2[1][l]);
                        deposit(mt,mrow,midx,mr[l],mi[l]);
                    }"""+d[q:]
    return d


def source(folder):
    fields = read('fields.c')
    for name in ('near.h','vector.h','widths.h','batch.h'):
        (folder/name).write_text(read(name))
    (folder/'pair_map.h').write_bytes(Path('checks/pair_map.h').read_bytes())
    fields = replace(fields,'int both, high, fast, split;','int both, high, fast, split; const int *rmap,*cmap;')
    trial = ['#include "pair_map.h"','static int experiment;',
             'API void fw_experiment(int mode){experiment=mode;}']
    widths,batches = read('widths.h'),read('batch.h')
    table = {4:[],8:[]}
    for k,kind in enumerate(NAMES[1:],1):
        for dual in (0,1):
            label = f'mode{k}_{dual}'
            trial += [f'#define FOUR {label}_4',f'#define EIGHT {label}_8',
                      widths.replace('"batch.h"',f'"{label}.h"')]
            (folder/(label+'.h')).write_text(specialize(batches,kind,dual))
            for v in table:
                table[v].append(f'{label}_{v}')
    fields = replace(fields,'#define FOUR group4','\n'.join(trial)+'\n#define FOUR group4')
    body = """    int *allocated=NULL;
    if(experiment && lanes>2 && !damped && !fine && (op.both || op.share>0.)){
        int active=1;
        if(experiment==2 || experiment==5){
            size_t n=(op.both?6u:3u)*(size_t)nt;
            allocated=malloc(2*n*sizeof(int));
            active=allocated && fill_half(r,allocated,nr,rows,3*nt,op.both)
                   && fill_half(c,allocated+n,nc,cols,3*nt,op.both);
            if(active){op.rmap=allocated;op.cmap=allocated+n;}
        }
        if(active){
            int index=2*(experiment-1)+op.both;
            use4=group_4[index];use8=group_8[index];
        }
    }
"""
    for v,names in table.items():
        fields = replace(fields,f'const Batch use{v}=',f'const Batch group_{v}[]={{'+','.join(names)+
                         '};\n    Batch use'+str(v)+'=')
    fields = replace(fields,'    if(lanes==8 && par[11]<4.)',body+'    if(lanes==8 && par[11]<4.)')
    fields = fields.replace('free(temporary);','free(allocated);free(temporary);')
    (folder/'fields.c').write_text(fields)


def build(rebuild=False):
    folder = Path('scratch/pair_trials')
    folder.mkdir(parents=True,exist_ok=True)
    file = folder/('trial.dll' if sys.platform=='win32' else 'trial.so')
    if rebuild or not file.exists():
        source(folder)
        subprocess.run(['zig','cc','-march=x86_64','-std=c11','-O3','-ffp-contract=off',
                        '-fno-math-errno','-Wall','-Wextra','-Werror','-shared','-s','-fPIC',
                        'fields.c','-lm','-o',file.name],check=True,cwd=folder)
    lib = ct.CDLL(str(file.resolve()))
    lib.fw_experiment.argtypes = [I]
    lib.fw_experiment.restype = None
    for name in ['fw_assemble','fw_panels','fw_lanes']:
        entry = getattr(lib,name)
        entry.argtypes = getattr(library(),name).argtypes
        entry.restype = I
    return lib


if __name__=='__main__':
    print(build(True).fw_lanes())
