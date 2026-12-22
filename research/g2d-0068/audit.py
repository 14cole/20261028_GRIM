"""Current stock and consolidated engines, then dense replay of both captured solution sets."""
import sys
sys.path.insert(0,'share')
from validate import panel,transfer,controls,arms,many,audit
arms['stock']='stock'
if __name__=='__main__':
    cases=panel+transfer+controls
    many(lambda k:audit('data/audit', k, ['stock','shared'] if cases.index(k)%2 else ['shared','stock'],kit='extra'),sys.argv[1:] or cases,3)
