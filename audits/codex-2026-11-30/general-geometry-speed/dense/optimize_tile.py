"""Move pair-local basis contractions to local small matrices; preserve every scalar sum."""
def pair_local(source):
    start=source.index('            for (int qi = 0; qi < q; ++qi)')
    stop=source.index('\n        }\n    }\n    return 0;',start)
    body=source[start:stop]
    hook='int64_t at = ((int64_t)(width * a + b) * plane + pair) * 2;'
    assert body.count(hook)==2
    body=body.replace(hook,'int at = 2*(width*a+b);')
    for key in ['s','k','kt']:
        body=body.replace('acc_'+key+'[','local_'+key+'[')
    # Do not assume all zero output from non-Python callers.
    localsrc='''            double local_s[2*MAX_WIDTH*MAX_WIDTH], local_k[2*MAX_WIDTH*MAX_WIDTH], local_kt[2*MAX_WIDTH*MAX_WIDTH];
            for (int ab=0; ab<width*width; ++ab) {
                int64_t dest=2*((int64_t)ab*plane+pair);
'''
    flush='''            for (int ab=0; ab<width*width; ++ab) {
                int64_t dest=2*((int64_t)ab*plane+pair);
'''
    for key,flag in [('s','want_s'),('k','want_k'),('kt','with_kt')]:
        localsrc+=f'                if ({flag}) {{local_{key}[2*ab]=acc_{key}[dest]; local_{key}[2*ab+1]=acc_{key}[dest+1];}}\n'
        flush+=f'                if ({flag}) {{acc_{key}[dest]=local_{key}[2*ab];acc_{key}[dest+1]=local_{key}[2*ab+1];}}\n'
    return source[:start]+localsrc+'            }\n'+body+'\n'+flush+'            }\n'+source[stop:]
