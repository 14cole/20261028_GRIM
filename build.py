"""Linux scratch only, create a copy next to the original for a separate comparison."""
import sys,subprocess,hashlib
from pathlib import Path
here=Path(__file__).resolve().parent
root=Path(sys.argv[1])
raw=(root/'far.c').read_text()
def variant(name):
    observe=name=='count'
    if name=='original':return raw
    fixed=name in ('safe','count')
    if fixed:name='guard'
    folded=name in ('fold','unroll','guard')
    inc='wide' if folded else name
    code=(here/(inc+'.inc')).read_text()
    if folded:
        code=code.replace('WIDE_INLINE int wide_p1',(here/'fold.inc').read_text()+'\nWIDE_INLINE int wide_p1')
        code=code.replace('target("avx512f")','target("avx512f,avx512dq")').replace('__builtin_cpu_supports("avx512f")','(__builtin_cpu_supports("avx512f") && __builtin_cpu_supports("avx512dq"))')
        left=code.index('    for(int c=0;c<(kt?6:4);c++){\n        double *dst')
        right=code.index('    return 1;',left)
        code=code[:left]+'''    fold8(reduced,0,q,wp,plane,s,k);
    if(kt)fold8(reduced,4,q,wp,plane,t,NULL);
'''+code[right:]
        if name=='unroll':
            code=code.replace('    for(int c=0;c<(kt?6:4);c++){','    #pragma GCC unroll 6\n    for(int c=0;c<6;c++){\n        if(c>3 && !kt) break;')
    s=raw.replace('/* acc[ab]',code+'\n/* acc[ab]')
    s=s.replace('    if (fast) for',"""#ifdef WIDE_AVAILABLE
    int use_wide=fast && (q==5 || q==7) && WIDE_AVAILABLE();
#endif
    if (fast) for""")
    s=s.replace('            if (fast && linear_pair',"""#ifdef WIDE_AVAILABLE
            if (use_wide && wide_run(&table,q,obs_pts+2*i*q,src_pts+2*j*q,on,sn,
                obs_normal_deriv,with_kt,wp,&hint,plane,acc_s+2*pair,
                acc_k+2*pair,with_kt?acc_kt+2*pair:NULL))continue;
#endif
            if (fast && linear_pair""")
    assert 'int use_wide' in s and 'use_wide && wide_run' in s
    if name=='guard':
        s=s.replace('#define WIDE_AVAILABLE()', (here/'guard.inc').read_text()+'\n#define WIDE_AVAILABLE()')
        s=s.replace('&& WIDE_AVAILABLE();','''&& WIDE_AVAILABLE() && mb && nb &&
        short_set(obs_pts,mb,q,k_re*k_re+k_im*k_im) &&
        short_set(src_pts,nb,q,k_re*k_re+k_im*k_im);''')
    if fixed:
        s=s.replace('&& WIDE_AVAILABLE() && mb','&& bounds[0]<=GHOST_EPS && WIDE_AVAILABLE() && mb')
        assert 'bounds[0]<=GHOST_EPS' in s
    if observe:
        s=s.replace('#define GHOST_EPS','static _Thread_local uint64_t counts[5];\nEXPORT uint64_t count_at(int i){return counts[i];}\n#define GHOST_EPS')
        s=s.replace('if (use_wide && wide_run','++counts[0]; counts[1]+=q*q; if(use_wide)++counts[2];\n            if (use_wide && wide_run')
        s=s.replace('acc_kt+2*pair:NULL))continue;', 'acc_kt+2*pair:NULL)){++counts[3];counts[4]+=q*q;continue;}')
    return s
for name in sys.argv[2:]:
    path=root/(name+'.c')
    path.write_text(variant(name))
    out=root/(name+'.so')
    subprocess.check_call(['gcc','-O3','-std=c99','-ffp-contract=off','-shared','-fPIC',str(path),'-o',str(out),'-lm'])
    print(name,hashlib.sha256(out.read_bytes()).hexdigest(),flush=True)
