"""Read fixed-size Exodus arrays from a netCDF classic CDF-5 stream.

The XDR layout and type numbers follow the Unidata file-format
specification. Leave record variables (such as transient results) alone.
"""
import math
import os

import numpy as np

from .topology import check


_TYPES = {1:'i1',2:'S1',3:'>i2',4:'>i4',5:'>f4',6:'>f8',7:'u1',8:'>u2',9:'>u4',10:'>i8',11:'>u8'}


def read_classic(path,wanted,cancel=None):
    with open(path,'rb') as f:
        size = os.fstat(f.fileno()).st_size
        def read(n):
            if n<0 or n>size-f.tell():
                raise ValueError("Truncated netCDF data")
            data = f.read(n)
            if len(data)!=n:
                raise ValueError("Short netCDF read")
            return data
        signature = read(4)
        if signature not in (b'CDF\x01',b'CDF\x02',b'CDF\x05'):
            raise ValueError("Unknown netCDF format")
        width = 8 if signature[-1]==5 else 4
        def number(n=width):
            return int.from_bytes(read(n),'big')
        def padded(n,limit):
            if n>limit:
                raise ValueError("Excessive netCDF header field")
            value = read(n)
            read(-n%4)
            return value
        def name():
            return padded(number(),1<<18).decode('utf-8')
        def entries(tag):
            kind,total = number(4),number()
            if ((kind!=tag and (kind or total)) or total>min(size//8,1<<20)):
                raise ValueError("Malformed netCDF header list")
            return range(total)
        def dtype():
            kind = number(4)
            if kind not in _TYPES:
                raise ValueError("Unsupported netCDF number format")
            return np.dtype(_TYPES[kind])
        def attributes():
            kind = b''
            for _ in entries(12):
                key = name()
                ty = dtype()
                data = padded(ty.itemsize*number(),1<<26)
                if key=='elem_type':
                    if ty.kind!='S':
                        raise ValueError("Exodus element type is not a string")
                    kind = data
            return kind
        number()  # record count
        dimensions = []
        for _ in entries(10):
            name()
            dimensions.append(number())
        attributes()
        variables = {}
        for _ in entries(11):
            check(cancel)
            key = name()
            rank = number()
            if rank>1024:
                raise ValueError("Too many axes in netCDF array")
            indices = [number() for i in range(rank)]
            if any(i>=len(dimensions) for i in indices):
                raise ValueError("Unknown netCDF dimension")
            kind = attributes()
            ty = dtype()
            count = number()
            offset = number(4 if signature[-1]==1 else 8)
            if not wanted(key):
                continue
            shape = tuple(dimensions[i] for i in indices)
            length = math.prod(shape)*ty.itemsize
            if not length or rank>2 or key in variables:
                raise ValueError("Expected fixed-size, unique Exodus arrays")
            if length>count or length>size-offset:
                raise ValueError("Exodus array extends beyond its netCDF storage")
            variables[key] = shape,ty,kind,offset,length
        arrays,kinds = {},{}
        end = f.tell()
        for key,(shape,ty,kind,offset,length) in sorted(variables.items(),key=lambda kv:kv[1][3]):
            check(cancel)
            if offset<end:
                raise ValueError("Overlapping Exodus arrays")
            f.seek(offset)
            arrays[key] = np.frombuffer(read(length),dtype=ty).reshape(shape)
            kinds[key] = kind
            end = offset+length
        return arrays,kinds
