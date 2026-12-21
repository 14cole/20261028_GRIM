"""Make a disposable research variant of fields.py in a scratch copy of the 0023 overlay."""
from pathlib import Path
import sys,difflib,hashlib
p=Path(sys.argv[1])/'ghost_backend/twod/fields.py'
raw=p.read_bytes()
assert hashlib.sha256(raw).hexdigest()==sys.argv[2]
s=raw.decode().replace('\r\n','\n')
def rep(a,b):
    global s
    assert s.count(a)==1,a
    s=s.replace(a,b)
rep('    from ghost_backend.compressed.factor import CompressedFactor','''    from ghost_backend.compressed.factor import CompressedFactor
    from ghost_backend.compressed.hmatrix import HMatrixRejected
    from ghost_backend.execution.errors import OperatorIntegrityError''')
rep('    completed = False','    completed = False\n    streaming_started = False')
rep('        replayed = False','        operator_changed = False')
rep("""                    if replayed or matrix.assembly_generation != generation + 1:
                        raise RuntimeError('Unstable compressed operator during angular sweep.')""","""                    if operator_changed or matrix.assembly_generation != generation + 1:
                        message = 'Unstable compressed operator during angular sweep.'
                        if streaming_started:
                            message += ' Discard this cut.'
                        raise RuntimeError(message)
                    # Count a first-batch change even when no buffered angles need replay.
                    operator_changed = True""")
rep('                        replayed = True\n','')
rep('                        receive_cut(index, field[index-start], residuals[index])','''                        streaming_started = True
                        receive_cut(index, field[index-start], residuals[index])''')
rep('    finally:\n        if loads is not None:',"""    except (HMatrixRejected, OperatorIntegrityError) as error:
        if streaming_started:
            # Keep the backend failure type for the outer recovery policy.
            raise type(error)('Discard this cut. ' + str(error)) from error
        raise
    finally:
        if loads is not None:""")
out=s.replace('\n','\r\n').encode() if b'\r\n'in raw else s.encode()
p.write_bytes(out)
t=b'tools/GHOST/ghost_backend/twod/fields.py'
delta=b''.join(difflib.diff_bytes(difflib.unified_diff,raw.splitlines(True),out.splitlines(True),b'a/'+t,b'b/'+t))
Path('guard.patch').write_bytes(delta)
print(hashlib.sha256(delta).hexdigest())
