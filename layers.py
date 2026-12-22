"""Only for nested transmission layouts. Leave quadrature, scaling of equations and validation alone."""
from ghost_backend.compressed import hmatrix as h
from types import SimpleNamespace
from candidates import record

def nested(t):
    layout=getattr(t.oracle,'layout',None)
    return h._multiple_transmitting_interfaces(layout) and any(
        min(i['r_m'],i['r_p'])>0 for i in layout['ifaces'])

def install(mode):
    pair,fit=h._paired_densities,h._fit_scales
    assert mode in ('pair','row','balance','cap','mild','rows')
    def paired(targets):
        return pair(targets) or all(nested(t) for t in targets)
    def scales(t):
        if not nested(t):return fit(t)
        record(layers=1)
        if mode=='pair':return fit(t)
        r,c=t.compression_rows,t.compression_columns
        proxy=SimpleNamespace(tree=SimpleNamespace(weighted=True),near=t.near,n=t.n,
            compression_rows=r,compression_columns=c,checkpoint=t.checkpoint)
        a,b=fit(proxy)
        if mode=='row':return a,c
        if mode=='balance':return a,b
        if mode=='cap':return r*(a/r).clip(max=2.), c*(b/c).clip(max=2.)
        if mode=='mild':return r*(a/r)**.5,c*(b/c)**.5
        return r*(a/r)**1.5,b
    h._paired_densities=paired
    h._fit_scales=scales

def guard():
    """Test the existing whole-batch correction rule against retained operator error."""
    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor as H
    from ghost_backend.compressed import hmatrix_factor as mod
    import inspect,textwrap
    check="getattr(self.a.oracle, 'kind', None) == 'sheet_dielectric'"
    def replace(fn):
        text=textwrap.dedent(inspect.getsource(fn))
        assert text.count(check)==1
        text=text.replace(check,'('+check+' or _nested(self.a))')
        space=dict(vars(mod),_nested=nested)
        exec(compile(text,'<retained nested check>','exec'),space)
        return space[fn.__name__]
    H.reconstruction_errors=replace(H.reconstruction_errors)
    H.solve=replace(H.solve)
    correction=H._sheet_refine
    def count(self,x,b,r):
        previous=self.event.get('sheet_corrected_columns',0)
        result=correction(self,x,b,r)
        record(guard_checks=1,corrected=self.event.get('sheet_corrected_columns',0)-previous)
        return result
    H._sheet_refine=count
