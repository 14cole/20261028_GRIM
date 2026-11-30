"""Conservative research test for identical directed vertex lists after floating-point translation."""
import numpy as np

def identity(polygons, electrical):
    representatives=[]
    if len(electrical)!=len(polygons):
        raise ValueError("each polygon needs an electrical key")
    # Choose the exemplar before clustering so parsing the bodies in another order
    # cannot revoke a demonstrated translation. Smaller coordinate magnitudes
    # generally keep more of the original shape's precision.
    order=sorted(range(len(polygons)),key=lambda j:(np.max(abs(polygons[j])),polygons[j].shape,polygons[j].tobytes()))
    labels=[None]*len(polygons)
    for index in order:
        xy,properties=polygons[index],electrical[index]
        for i,(model,key) in enumerate(representatives):
            if properties != key or xy.shape != model.shape:
                continue
            # Reconstruct every submitted point exactly using ONE finite displacement.
            # An anchor coordinate can itself have been rounded on translation.
            if any(np.array_equal(model+d,xy) for d in xy-model):
                break
        else:
            i=len(representatives)
            representatives.append((xy,properties))
        labels[index]=i
    by_first={}
    return [by_first.setdefault(x,len(by_first)) for x in labels]

def rekey(original, snapshot):
    bodies=original(snapshot)
    polygons=[]
    materials=[]
    for s in snapshot["segments"]:
        polygons.append(np.array([[r["x1"],r["y1"]] for r in s["point_pairs"]]))
        materials.append((tuple(s["properties"]),tuple(tuple(row) for row in snapshot["dielectrics"])))
    labels=identity(polygons,materials)
    return [(c,r,i,local) for (c,r,_,local),i in zip(bodies,labels,strict=True)]
