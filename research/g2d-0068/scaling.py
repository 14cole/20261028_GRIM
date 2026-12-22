"""Second family members, two solver threads in an isolated pair of CPUs."""
import sys
sys.path.insert(0,'share')
from campaign import panel
from runner import pair
for i,key in enumerate(panel[1::2]):
    for r in range(3):
        pair('scaling',key,0,(r+i+1)%2,rep=r,policy='compressed',threads=2,gb=2)
