"""Compile bit-preserving four-channel table interpolation variants outside the solver tree."""
from pathlib import Path
import argparse, subprocess, shutil, hashlib, json
p=argparse.ArgumentParser();p.add_argument('source', type=Path);a=p.parse_args()
out=Path(__file__).parent/'build'
out.mkdir(exist_ok=True)
native=a.source/'tools/GHOST/ghost_backend/twod/assembly/native'
raw=(native/'far.c').read_text()
begin=raw.index('    for (int c = 0; c < 2; ++c) {')
end=raw.index('    return 0;',begin)
fold='''    /* Shared distance, four independent real polynomial components. Preserve
       the order of operations within every channel. */
    double v[4];
    for (int c=0; c<4; ++c) v[c]=base[4*degree+c];
    for (int j=degree-1; j>=0; --j)
        for (int c=0; c<4; ++c) v[c]=v[c]*x+base[4*j+c];
    for (int c=0; c<4; ++c) out[c]=v[c];
'''
assert 'double re = base' in raw[begin:end]
unrolled=fold.replace('    for (int j=degree-1; j>=0; --j)', '    if (degree == 12) {\n' + ''.join('        for (int c=0;c<4;++c) v[c]=v[c]*x+base['+str(4*j)+'+c];\n' for j in range(11,-1,-1)) + '    } else for (int j=degree-1; j>=0; --j)')
from optimize_tile import pair_local
records={}
for name,source,extra in [('local',pair_local(raw),[]),('localjoint',pair_local(raw[:begin]+unrolled+raw[end:]),['-march=x86-64-v3']),('base',raw,[]),('v3',raw,['-march=x86-64-v3']),('unroll',raw[:begin]+unrolled+raw[end:],[]),('unrollv3',raw[:begin]+unrolled+raw[end:],['-march=x86-64-v3']),('joint',raw[:begin]+fold+raw[end:],[]),('jointv3',raw[:begin]+fold+raw[end:],['-march=x86-64-v3'])]:
    sourcefile=out/(name+'.c')
    sourcefile.write_text(source)
    so=out/(name+'.so')
    command=['gcc','-O3','-std=c99','-ffp-contract=off','-shared','-fPIC',*extra,str(sourcefile),'-o',str(so),'-lm']
    subprocess.run(command,check=True)
    records[name]={'flags':command[1:-4], 'sha256': hashlib.sha256(so.read_bytes()).hexdigest()}
records['shipping']=hashlib.sha256((native/'libghost_far.so').read_bytes()).hexdigest()
records['compiler']=subprocess.check_output(['gcc','--version'],text=True).splitlines()[0]
(out/'build.json').write_text(json.dumps(records,indent=2))
