"""Close the forced-tile cross-check following the separate 0070 Windows observation."""
from probe import arms
from run_audit import audit
import os
arms.update(combined='combined',tuned='tuned')
os.environ['GHOST_HMATRIX_MIN_UNKNOWNS']='1000000'
audit('data/pec','pecnear',['combined','tuned'],kit='jury')
