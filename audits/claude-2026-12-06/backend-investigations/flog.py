import json,sys
for n in sys.argv[1:]:
    r=json.load(open(f'results/{n}.json')); print('#####',n)
    last=None; run=[]
    def flush():
        if run: print('   errs %s trans=%s cols=%s n=%s: '%(run[0]['phase'],run[0]['trans'],run[0]['cols'],run[0]['n'])+' '.join('%.1e'%x['worst'] for x in run[:14])+(' ...(%d)'%len(run) if len(run)>14 else ''))
        del run[:]
    for x in r.get('factor_log',[]):
        if x['ev']=='err':
            key=(x['phase'],x['trans'],x['cols'],x['n'])
            if key!=last or (run and x['worst']>run[-1]['worst']*50): flush()
            last=key; run.append(x)
        else:
            flush(); last=None
            if x['ev']=='hbuild': print('  t=%s BUILD n=%s tol=%g %ss ok=%s inv=%.0f MiB op=%.0f MiB budget=%.0f MiB max_rank=%s blocks(top: rows,rank,err)=%s'%(x['t'],x['n'],x['tol'],x['seconds'],x['ok'],x['inverse_bytes']/2**20,x['operator_bytes']/2**20,x['budget']/2**20,x['max_rank'],[(b[0],b[2],'%.0e'%b[3]) for b in x['blocks'][:6]]))
            else: print('  t=%s %s'%(x['t'],{k:v for k,v in x.items() if k not in('t',)}))
    flush()
