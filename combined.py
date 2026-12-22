"""Combined research-only check, without the earlier endpoint kernel."""
def install():
    from compare import candidates,trial
    import memory,layers
    from ghost_backend.twod.formulations import sheet

    from ghost_backend.twod.assembly.session import current_session

    from ghost_backend.compressed.hmatrix_factor import HMatrixFactor as H
    candidates.install('together')
    before=(trial.sweep.solve,trial.sweep._sweep_qr,H.relative_errors,sheet.rhs_many)
    memory.install('light')
    use,qr,relative,make=trial.sweep.solve,trial.sweep._sweep_qr,H.relative_errors,sheet.rhs_many
    trial.sweep.solve,trial.sweep._sweep_qr,H.relative_errors,sheet.rhs_many=before
    # Limit all four lifetime edits to systems with a paired H operator.
    def shared(f):
        return isinstance(f,H) and getattr(f.a,'evidence',{}).get('shared_query_targets')==2 and getattr(f.a.oracle,'kind',None)=='sheet'
    def rel(f,*args,**kw):
        return (relative if shared(f) else before[2])(f,*args,**kw)
    # Give the temporary-lifetime solve its own binding for the proposal.
    def scoped(f,*args,**kw):
        if shared(f):
            return use(f,*args,**kw)
        return before[0](f,*args,**kw)
    trial.sweep.solve=scoped
    H.relative_errors=rel
    def pinned(mesh,k0,angles,pol,endpoints):
        pending=getattr(current_session(),'pending',None)
        if pol=='TE' and pending and getattr(pending[1],'evidence',{}).get('shared_query_targets')==2:
            return make(mesh,k0,angles,pol,endpoints)
        return before[3](mesh,k0,angles,pol,endpoints)
    sheet.rhs_many=pinned
    layers.install('rows')
    layers.guard()
