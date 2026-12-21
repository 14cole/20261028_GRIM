"""Isolate the interaction with existing compression weights on four high-contrast cases."""
from probe import ROOT
import trial,sys
key,job=sys.argv[1:]
if key.startswith('cyl'):
    from circle import concentric
    trial.specimen=concentric
if job=='wradial':
    import radial
    radial.install()
assert job in ('wbase','wradial','checkw')
trial.entry(key,'dense' if job=='checkw' else 'weighted',0,ROOT/'work/check'/key,job)
