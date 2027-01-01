"""Compact NPZ storage for bit-identical benchmark output grids."""
import numpy as np


def package(path,data):
    names,store = {},{}
    for name,x in data.items():
        if x.dtype.kind!='c':
            raise ValueError(f"Expected a complex field for {name}")
        key = x.shape,x.dtype,x.tobytes()
        if key in names:
            store[name] = np.array(names[key])
        else:
            names[key] = name
            store[name] = x
    np.savez_compressed(path,**store)


def field(archive,key):
    x = archive[key]
    if x.dtype.kind=='U':
        x = archive[x.item()]
    if x.dtype.kind!='c':
        raise ValueError(f"Invalid target for {key}")
    return x
