"""Record the rejected 5 GHz 16-mode EFIE diagnostic before raising the cap."""
from onepiece import run,HERE
from ghost_backend.bor.options import ModalConvergenceError
try:
    run(5,4,8,16,'efie')
except ModalConvergenceError as e:
    (HERE/'mode_attempt.txt').write_text(type(e).__name__+': '+str(e)+'\n')
else:
    raise RuntimeError('The low-cap solve passed. Recheck the recorded tail conclusion.')
