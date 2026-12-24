"""speed.py in GHOST's Automatic mode, for a run without arguments: speed_automatic.py CHECKOUT"""
import runpy
import sys
from pathlib import Path

script = str(Path(__file__).resolve().with_name('speed.py'))
sys.argv = [script, sys.argv[1], 'dome,teeth,duct,coated wing', '4', '1.5', 'automatic']
runpy.run_path(script, run_name='__main__')
