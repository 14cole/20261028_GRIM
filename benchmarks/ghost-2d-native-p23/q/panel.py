import sys
sys.path.insert(0,'challenge')
import shapes
primary=['p'+str(2+i)+'_'+k for pair in shapes.FAMILIES.values() for i,k in enumerate(pair)]
cross=['p'+str(3-i)+'_'+k for pair in shapes.FAMILIES.values() for i,k in enumerate(pair)]
linear=[p[0] for p in shapes.FAMILIES.values()]
stress=['finP3','offsetP2','xfer_p2','xfer_mag','skew400','pecnear','xfer_three','extreme']
