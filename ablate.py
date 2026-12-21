"""Factorial contrasts with fixed 0.05 final truncation fraction. No product edits."""
import json,sys
from probe import ROOT, h, run

if __name__=='__main__':
    kind=sys.argv[1]
    rep=int(sys.argv[2])
    name=kind+(str(rep) if rep else '')
    if kind=='ref2':
        import evaluate
        evaluate.TAGS=('scale','scale1','scale2','pair','s')
        run(name,'ref',0,4)
    else:
        assert kind in ('scale','pair')
        if kind=='scale':
            h._paired_densities=lambda targets:False
            h._truncation_fraction=lambda targets:.05
        if kind=='pair':
            h._fit_scales=lambda t:(t.compression_rows,t.compression_columns)
        run(name,'w',rep,1)
        # 'w' records the parent experiment. Keep actual switches explicit.
        d=ROOT/'local'/name
        a=json.loads((d/'stats.json').read_text())
        assert all(r['weighted'] and r['tail']==.05 for r in a['batches'])
        print('scaling',kind=='scale','paired interpolation',kind=='pair',flush=True)
