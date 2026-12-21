"""Bind the intercepted assembly to live module attributes, including fault hooks."""
import types,inspect
def rebind(h):
    f=inspect.unwrap(h._assemble)
    # The research implementation supplied two extra helpers to the module.
    # Resolve everything else through h, including test-only replacements.
    for key in ('_direct','_correct'):
        setattr(h,key,f.__globals__[key])
    h._assemble=h.timed_stage('hmatrix_assembly')(types.FunctionType(f.__code__,vars(h),f.__name__,f.__defaults__,f.__closure__))
