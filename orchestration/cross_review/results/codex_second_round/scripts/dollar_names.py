"""Dataset names with dollar signs in the Plotting tab: is the name drawn as it is, does any plot fail?
CHECKOUT KIND OUT.png NAME"""
import sys, os, io, contextlib
sys.dont_write_bytecode = True
T, kind, out, name = sys.argv[1:5]; sys.path[:0] = [T, T+'/tools/GHOST']
os.environ.setdefault('QT_QPA_PLATFORM', 'offscreen')
import numpy as np, logging
logging.getLogger('matplotlib').setLevel(logging.ERROR)
from GRIM_Backend.tests import test_plot_window as W
from GRIM_Backend.datasets.grid import RcsGrid
class One(W.WindowTestCase):
    def runTest(self): pass
one = One(); One.setUpClass(); one.setUp()
az = np.arange(0., 360., 5.); fr = np.array([9., 10.])
one.add(RcsGrid(az, [0.], fr, ['VV', 'HH'], (3+np.cos(np.deg2rad(4*az)))[:, None, None, None]*np.ones((1, 1, 2, 2))*(1+0j)), name)
errors = io.StringIO(); problem = ''
with contextlib.redirect_stderr(errors):
    try:
        one.select(0); one.click(kind); one.settle()
    except Exception as e: problem = type(e).__name__+' '+str(e)[:120].replace('\n', ' ')
said = [l for l in errors.getvalue().splitlines() if l and not l.startswith((' ', 'Traceback', 'propagate'))]
one.window.grab().save(out)
print(kind, repr(name), '|', problem or 'no refusal', '| tracebacks', errors.getvalue().count('Traceback'), '|', (said or [''])[-1][:110], '| status:', one.window.status.currentMessage()[:110])
sys.stdout.flush(); os._exit(0)
