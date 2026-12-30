"""Fixed control and new geometry IDs. Each input has seven azimuths and two channels."""
import numpy as np
DEV=(1057,1043)
REPEAT=(0,13,18,23,32,39,49,55,64,78,1074,1089,1107)
FRESH=(1126,1145,1167,1171,1196)
ALL=DEV+REPEAT+FRESH
METHODS=('stock','local','quartered','combined','sides','radius')
ACTIONS=('base','mirror','turn','cycle')
AZ=np.array([11.,11.0001,37.,79.5,103.,161.,213.])
F=np.array([2.,5.,5.0001,10.])
EL=13.
def group(i):
    return 'development' if i in DEV else 'repeat' if i in REPEAT else 'new'
def jobs(method):
    return DEV if method in ('sides','radius') else ALL
