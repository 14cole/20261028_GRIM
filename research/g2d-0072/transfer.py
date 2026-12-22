"""Larger independent geometries. Hold the selected correction at G2D-0071 settings."""
import sys
from pair import pairs
k=sys.argv[1]
assert k in ('pebbles','sails','talon')
a=['refined','tuned']
if k=='pebbles':a.reverse()
pairs('large',[k],*a)
