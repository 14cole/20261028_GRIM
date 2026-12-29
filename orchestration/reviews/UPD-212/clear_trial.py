"""clear_trial.py CHECKOUT: writes a trial against the fault of tiny fillets into the checkout. An edge that stands for a rounding is lifted over every point of the skin that it joins, not only over the bends that count"""
import sys
path=sys.argv[1]+'/GRIM_Backend/po/calculation/small_roundings.py'; s=open(path,newline='').read()
old='''        for k in (0, 1):
            np.maximum.at(clear[:, k], row, np.einsum("ij,ij->i", points - middle[row], normals[row, k]))
'''
new='''        # The narrow strips of a tiny rounding have the normal of the wall, so not all of them bend.
        passing = np.flatnonzero((way.stop <= reach) & (spot[way.bend] >= 0))
        row = spot[way.bend[passing]]
        points = way.point[passing] - start[row]
        for k in (0, 1):
            np.maximum.at(clear[:, k], row, np.einsum("ij,ij->i", points - middle[row], normals[row, k]))
'''
assert s.count(old)==1; open(path,'w',newline='').write(s.replace(old,new)); print('patched')
