"""Generate a reproducible delta in a *private copy* of the corrected, consistent tree."""
import hashlib,sys,difflib
from pathlib import Path
root=Path(sys.argv[1])
parts=[]
def change(file,digest,edits):
    rel='ghost_backend/twod/'+file
    path=root/rel
    raw=path.read_bytes()
    assert hashlib.sha256(raw).hexdigest()==digest
    data=raw.decode().replace('\r\n','\n')
    for before,after in edits:
        assert data.count(before)==1,before
        data=data.replace(before,after)
    new=data.replace('\n','\r\n').encode() if b'\r\n' in raw else data.encode()
    path.write_bytes(new)
    t=b'tools/GHOST/'+rel.encode()
    parts.extend(difflib.diff_bytes(difflib.unified_diff,raw.splitlines(True),new.splitlines(True),b'a/'+t,b'b/'+t))
change('fields.py','830446b58bb5d629cc7f8893da814382fc17688cb088015b21e059a8bd6347d0',[
('        replayed = False','        operator_changed = False'),
('if replayed or matrix.assembly_generation','if operator_changed or matrix.assembly_generation'),
("raise RuntimeError('Unstable compressed operator during angular sweep.')",
 "raise RuntimeError('Unstable compressed operator during angular sweep.')\n                    operator_changed = True"),
('                        replayed = True\n','')])
common='@prepared_execution\n@configured_execution\n@profiled_solve\n'
one=common+'@bistatic_kernels\ndef solve_bistatic_rcs_2d_single_polarization('
both=common+'@shared_assembly\n@bistatic_kernels\ndef solve_bistatic_rcs_2d('
guard='''from contextvars import ContextVar as _StreamContext
from functools import wraps as _stream_wraps

_bistatic_delivery = _StreamContext("bistatic_delivery", default=None)


def _guard_delivery(solve):
    """The two co-polarized channels share one provisional set of cuts."""
    @_stream_wraps(solve)
    def guarded(*args, **kwargs):
        if (kwargs.get('_shared_discretization_cache') is not None
                and _bistatic_delivery.get() is not None):
            return solve(*args, **kwargs)
        state = [None]
        token = _bistatic_delivery.set(state)
        try:
            return solve(*args, **kwargs)
        except BaseException as exc:
            if state[0] is not None:
                # Keep the original exception, args, diagnostics and cancellation semantics.
                try:
                    exc.ghost_discard_frequency_ghz = state[0]
                    exc.add_note(f"Discard all uncommitted bistatic cuts in this call, "
                                 f"including both channels at {state[0]:g} GHz.")
                except Exception:
                    pass  # reporting must never mask the original failure
            raise
        finally:
            _bistatic_delivery.reset(token)
    return guarded


'''
change('solver.py','bd6c3bcb6b44cab4d14c81ad1786aad0153c320fe89b112c2f2ced54e4f90bd4',[
(one,guard+'@_guard_delivery\n'+one),(both,'@_guard_delivery\n'+both),
('            inc_deg = inc_angles[index]\n            widths = _rcs_sigma_from_amp(amplitude, k0)',
 '            _bistatic_delivery.get()[0] = float(freq_ghz)\n            inc_deg = inc_angles[index]\n            widths = _rcs_sigma_from_amp(amplitude, k0)')])
Path('stream.patch').write_bytes(b''.join(parts))
