"""Small, read-only netCDF-4/HDF5 geometry reader for Exodus arrays.

Implements selected records from The HDF Group's HDF5 File Format
Specification (version 4). No external links, plugins, variable-length
numeric data, shared message tables or general HDF5 editing. Unsupported
encodings are distinct from invalid or incomplete data.
"""
from __future__ import annotations

import math
from mmap import mmap, ACCESS_READ
import struct
import zlib

import numpy as np

from .topology import check


class Unsupported(ValueError):
    """This feature needs a general HDF5 reader."""


def require(ok):
    if not ok:
        raise ValueError("Damaged or incomplete HDF5 mesh metadata")


def integer(data,at,width=8):
    require(0<=at and at+width<=len(data))
    return int.from_bytes(data[at:at+width],'little')


def checksum(data):
    """HDF5's noncryptographic metadata checksum (Jenkins lookup3 parameters).

    This Python implementation uses the rotation constants of Bob Jenkins'
    public-domain lookup3 as required for byte-level interoperability.
    """
    mask = 0xffffffff
    def rot(x,n):
        return ((x<<n)|(x>>(32-n)))&mask
    a = b = c = (0xdeadbeef+len(data))&mask
    off = 0
    if not data:
        return c
    while off+12<len(data):
        u,v,w = struct.unpack_from('<III',data,off)
        off += 12
        a,b,c = (a+u)&mask,(b+v)&mask,(c+w)&mask
        for n in (4,6,8,16,19,4):
            a,b,c = b,(c+b)&mask,((a-c)&mask)^rot(c,n)
    u,v,w = struct.unpack('<III',data[off:].ljust(12,b'\0'))
    a,b,c = (a+u)&mask,(b+v)&mask,(c+w)&mask
    for n in (14,11,25,16,4,14,24):
        a,b,c = b,((c^b)-rot(b,n))&mask,a
    return b


def link(data):
    if data[0]!=1:
        raise Unsupported("Unsupported HDF5 link record")
    flags = data[1]
    p = 2
    if flags&8:
        if data[p]!=0:
            raise ValueError("Only local hard links are allowed in Exodus geometry")
        p += 1
    p += 8*bool(flags&4)+bool(flags&16)
    width = 1<<(flags&3)
    length = integer(data,p,width)
    p += width
    require(0<length and p+length+8==len(data))
    return data[p:p+length].decode('utf-8'),integer(data,p+length)


class Reader:
    def __init__(self,file,cancel=None):
        self.cancel = cancel
        self.file = file
        self.end = len(file)
        self.seen = set()
        require(self.file[:8]==b'\x89HDF\r\n\x1a\n')
        if self.file[8] not in (2,3) or self.file[9:11]!=b'\x08\x08':
            raise Unsupported("Unsupported HDF5 superblock")
        data = self.checked(0,48)
        require(data[11]==0 and integer(data,12)==0)
        self.end = integer(data,28)
        require(48<=self.end<=len(file))
        self.root = integer(data,36)

    def block(self,pos,n,magic=None):
        check(self.cancel)
        require(pos>=0 and 0<=n<=self.end-pos and n<=2**31)
        if magic is not None:
            require(self.file[pos:pos+len(magic)]==magic)
        return self.file[pos:pos+n]

    def checked(self,pos,n,magic=None):
        require(4<=n<=1<<24)
        data = self.block(pos,n,magic)
        if checksum(data[:-4])!=integer(data,n-4,4):
            raise ValueError("HDF5 metadata checksum mismatch")
        return data[:-4]

    def unique(self,pos):
        require(pos not in self.seen and len(self.seen)<1<<20)
        self.seen.add(pos)

    def messages(self,at):
        self.unique(at)
        prefix = self.block(at,6,b'OHDR\x02')
        flags = prefix[5]
        width = 1<<(flags&3)
        p = 6+16*bool(flags&32)+4*bool(flags&16)
        count = integer(self.file,at+p,width)
        body = self.checked(at,p+width+count+4)
        queue = [(body,p+width)]
        step = 4+2*bool(flags&4)
        while queue:
            body,p = queue.pop()
            while p+step<=len(body):
                kind,n,attr = struct.unpack_from('<BHB',body,p)
                p += step
                require(p+n<=len(body))
                data = body[p:p+n]
                p += n
                if attr&2:
                    raise Unsupported("Shared HDF5 object header message")
                if kind==16:
                    off,size = integer(data,0),integer(data,8)
                    self.unique(off)
                    queue.append((self.checked(off,size,b'OCHK'),4))
                elif kind:
                    yield kind,data

    def records(self,at):
        """Group links by name, B-tree version 2."""
        self.unique(at)
        head = self.checked(at,38,b'BTHD\0\x05')
        size = integer(head,6,4)
        stride,levels = integer(head,10,2),integer(head,12,2)
        root,count,total = integer(head,16),integer(head,24,2),integer(head,26)
        require(10<stride<128 and levels<=8 and size>=stride+10 and total<=1<<20)
        limit = (size-10)//stride
        counts = max(1,(limit.bit_length()+7)//8)
        extras = [0,0]
        children = limit
        for _ in range(1,levels):
            maximum = (size-10-8-counts-extras[-1])//(stride+8+counts+extras[-1])
            children = (maximum+1)*children+maximum
            extras.append(max(1,(children.bit_length()+7)//8))
        def node(pos,depth,num):
            self.unique(pos)
            step = 8+counts+extras[depth]
            length = 10+num*stride+((num+1)*step if depth else 0)
            require(length<=size)
            data = self.checked(pos,length,b'BTIN\0\x05' if depth else b'BTLF\0\x05')
            p = 6
            for _ in range(num):
                yield data[p+4:p+stride]
                p += stride
            if depth:
                for _ in range(num+1):
                    yield from node(integer(data,p),depth-1,integer(data,p+8,counts))
                    p += step
        records = list(node(root,levels,count))
        require(len(records)==total)
        return records

    def dense_links(self,heap,index):
        """Resolve managed link IDs in the group's fractal heap."""
        self.unique(heap)
        start = self.block(heap,10,b'FRHP\0')
        if integer(start,7,2):
            raise Unsupported("Filtered group heap")
        head = self.checked(heap,146)
        ident = integer(head,5,2)
        cols = integer(head,110,2)
        base,largest = integer(head,112),integer(head,120)
        width = (integer(head,128,2)+7)//8
        block,rows = integer(head,132),integer(head,140,2)
        require(1<=width<=8 and width+1<ident<=width+9 and cols>0 and
                0<base<=largest<=1<<24 and rows<128)
        size_bytes = ident-width-1
        blocks = {}
        if rows:
            if rows>2+int(math.log2(largest/base)):
                raise Unsupported("Nested HDF5 group heap")
            indirect = self.checked(block,17+width+8*cols*rows,b'FHIB\0')
            require(integer(indirect,5)==heap)
        for entry in self.records(index):
            if len(entry)!=ident or entry[0]!=0:
                raise Unsupported("Non-managed group link")
            offset = integer(entry,1,width)
            length = integer(entry,1+width,size_bytes)
            row = max(0,(offset//(base*cols)).bit_length())
            size = base<<max(0,row-1)
            if rows:
                require(row<rows)
                slot = row*cols+offset//size-(cols if row else 0)
                pos = integer(indirect,13+width+8*slot)
            else:
                pos = block
            if pos not in blocks:
                self.unique(pos)
                data = self.block(pos,size,b'FHDB\0')
                require(integer(data,5)==heap)
                if head[9]&2:
                    p = 13+width
                    require(checksum(data[:p]+b'\0'*4+data[p+4:])==integer(data,p,4))
                blocks[pos] = data
            data = blocks[pos]
            p = offset-integer(data,13,width)
            require(13+width<=p and p+length<=len(data))
            yield link(data[p:p+length])

    def links(self):
        for kind,data in self.messages(self.root):
            if kind==6:
                yield link(data)
            elif kind==2:
                p = 2+8*bool(data[1]&1)
                h = integer(data,p)
                if h!=2**64-1:
                    yield from self.dense_links(h,integer(data,p+8))
            elif kind==17:
                raise Unsupported("Legacy HDF5 symbol table")

    def chunks(self,at,rank,depth=0):
        """Traverse legacy raw-data chunk B-trees used by netCDF-4."""
        self.unique(at)
        header = self.block(at,24,b'TREE\x01')
        level = header[5]
        require(depth+level<=16)
        entries = integer(header,6,2)
        step = 16+8*(rank+1)
        data = self.block(at+24,entries*step)
        for p in range(0,len(data),step):
            pos = integer(data,p+step-8)
            if level:
                yield from self.chunks(pos,rank,depth+1)
                continue
            offsets = tuple(integer(data,p+8+8*i) for i in range(rank))
            require(integer(data,p+8+8*rank)==0)
            yield offsets,pos,integer(data,p,4),integer(data,p+4,4)

    def chunked(self,layout,filters,shape,dtype):
        if layout[0]!=3:
            raise Unsupported("Unsupported HDF5 chunk index version")
        rank = layout[2]-1
        require(rank==len(shape))
        address = integer(layout,3)
        chunk = tuple(integer(layout,11+4*i,4) for i in range(rank))
        require(min(chunk)>0 and integer(layout,11+4*rank,4)==dtype.itemsize)
        count = math.prod((n+c-1)//c for n,c in zip(shape,chunk))
        nbytes = math.prod(chunk)*dtype.itemsize
        require(nbytes<=min(1<<30,self.end*1024) and count<1<<25)
        out = np.empty(shape,dtype)
        done = set()
        for key,pos,size,mask in self.chunks(address,rank):
            require(key not in done and size>0 and size<=2*nbytes+65536)
            done.add(key)
            require(all(i<n and i%c==0 for i,n,c in zip(key,shape,chunk)))
            data = self.block(pos,size)
            for i in reversed(range(len(filters))):
                if mask&(1<<i):
                    continue
                code,values = filters[i]
                if code==1:
                    try:
                        reader = zlib.decompressobj()
                        data = reader.decompress(data,nbytes+1)
                    except zlib.error as exc:
                        raise ValueError("Invalid deflated HDF5 chunk") from exc
                    require(reader.eof and not reader.unused_data and len(data)==nbytes)
                elif code==2:
                    require(values==[dtype.itemsize] and len(data)==nbytes)
                    data = np.frombuffer(data,'u1').reshape(dtype.itemsize,-1).T.copy()
                else:
                    raise Unsupported(f"Unsupported HDF5 filter {code}")
            require(memoryview(data).nbytes==nbytes)
            tile = np.frombuffer(data,dtype).reshape(chunk)
            output = tuple(slice(i,i+c) for i,c in zip(key,chunk))
            use = tuple(slice(0,n-i) for i,n in zip(key,shape))
            out[output] = tile[use]
        if len(done)!=count:
            raise ValueError("Exodus array has missing HDF5 chunks")
        return out

    def array(self,pos):
        attrs = []
        records = {}
        for kind,data in self.messages(pos):
            if kind==12:
                attrs.append(data)
            elif kind==7:
                raise ValueError("External storage is not allowed for Exodus data")
            elif kind in (1,3,8,11):
                require(kind not in records)
                records[kind] = data
        if not {1,3,8}<=records.keys():
            raise Unsupported("Expected HDF5 primitive dataset")
        space = records[1]
        if space[0]!=2 or space[3]!=1 or not 1<=space[1]<=2:
            raise Unsupported("Exodus variables require simple one- or two-dimensional data")
        shape = tuple(integer(space,4+8*i) for i in range(space[1]))
        dtype = primitive(records[3])
        size = math.prod(shape)*dtype.itemsize
        require(0<size<=min(2**31,self.end*1024))
        layout = records[8]
        if layout[0] not in (3,4):
            raise Unsupported("Unsupported HDF5 storage version")
        if layout[1]==2:
            a = self.chunked(layout,pipeline(records.get(11)),shape,dtype)
        elif layout[1]==1:
            address = integer(layout,2)
            require(integer(layout,10)==size)
            a = np.frombuffer(self.block(address,size),dtype).reshape(shape)
        elif layout[1]==0:
            require(integer(layout,2,2)==size and len(layout)==4+size)
            a = np.frombuffer(layout[4:],dtype).reshape(shape)
        else:
            raise Unsupported("Unsupported HDF5 storage layout")
        return a,element_type(attrs)


def primitive(data):
    """NetCDF integer, IEEE floating point or single-byte character."""
    kind = data[0]&15
    flags = integer(data,1,3)
    count = integer(data,4,4)
    endian = '>' if flags&1 else '<'
    if kind==3 and count==1:
        return np.dtype('S1')
    if kind in (0,1) and count in (1,2,4,8) and integer(data,8,4)==(8*count)<<16:
        if kind==0 and not flags&~9:
            return np.dtype(endian+('i' if flags&8 else 'u')+str(count))
        ieee = {4:(0x1f20,b'\x17\x08\0\x17\x7f\0\0\0'),
                8:(0x3f20,b'\x34\x0b\0\x34\xff\x03\0\0')}
        if kind==1 and ieee.get(count)==(flags&~1,data[12:20]):
            return np.dtype(endian+'f'+str(count))
    raise Unsupported("Unsupported HDF5 Exodus scalar type")


def element_type(attrs):
    for data in attrs:
        if data[0] not in (2,3):
            raise Unsupported("Unsupported HDF5 attribute layout")
        p = 9 if data[0]==3 else 8
        length = integer(data,2,2)
        if data[p:p+length].rstrip(b'\0')!=b'elem_type':
            continue
        p += length
        if not data[1] and data[p]&15==3:
            size = integer(data,p+4,4)
            p += integer(data,4,2)+integer(data,6,2)
            require(p+size<=len(data))
            return data[p:p+size]
        raise Unsupported("Unsupported element type attribute")
    return b''


def pipeline(data):
    if not data:
        return []
    if data[0]!=2:
        raise Unsupported("Unsupported HDF5 filter description")
    p = 2
    result = []
    for _ in range(data[1]):
        code = integer(data,p,2)
        if code>=256:
            raise Unsupported("Custom HDF5 filters are not supported")
        n = integer(data,p+4,2)
        p += 6
        values = [integer(data,p+4*i,4) for i in range(n)]
        p += 4*n
        result.append((code,values))
    require(p==len(data))
    return result


def read(path,wanted,cancel=None):
    with open(path,'rb') as stream,mmap(stream.fileno(),0,access=ACCESS_READ) as mm:
        reader = Reader(mm,cancel)
        arrays,kinds = {},{}
        for name,pos in reader.links():
            if wanted(name):
                require(name not in arrays)
                arrays[name],kinds[name] = reader.array(pos)
        return arrays,kinds
