"""Time the real panel builder, with output and input fingerprints outside its timer."""
import os
if os.environ.get("GHOST_PANEL_PROBE"):
    import functools, hashlib, inspect, json, pathlib, pickle, sys, time
    from ghost_backend.twod import geometry, solver

    def digest(data):
        return hashlib.sha256(data).hexdigest()
    original=geometry._build_panels
    sig=inspect.signature(original)
    @functools.wraps(original)
    def build(*a,**kw):
        start=time.perf_counter()
        panels=original(*a,**kw)
        stop=time.perf_counter()
        params=sig.bind(*a,**kw).arguments
        snap=params["geometry_snapshot"]
        def identity(value):
            return digest(json.dumps(value,default=str,sort_keys=True).encode())
        # Build a deterministic stream of *every* Panel dataclass field, in order.
        # Plain tuples avoid pickle memo differences caused by irrelevant aliases.
        h=hashlib.sha256()
        for panel in panels:
            record=[tuple(v.tolist()) if hasattr(v,"tolist") and getattr(v,"ndim",0)>0 else v
                    for v in vars(panel).values()]
            h.update(pickle.dumps(record,protocol=4))
        stack=[]
        frame=sys._getframe(1)
        while frame and len(stack)<8:
            stack.append(frame.f_code.co_name); frame=frame.f_back
        event=dict(pid=os.getpid(),start=start,seconds=stop-start,panels=len(panels),contents=h.hexdigest(),snapshot=identity(snap),
                   GHz=params.get("frequencies_ghz"),wavelength=params.get("min_wavelength"),
                   segment_wavelengths=params.get("segment_wavelengths"),caller=stack)
        out=pathlib.Path(os.environ["GHOST_PANEL_PROBE"])/f"calls-{os.getpid()}.jsonl"
        with out.open("a") as fp: fp.write(json.dumps(event,default=str)+"\n")
        return panels
    geometry._build_panels=solver._build_panels=build
