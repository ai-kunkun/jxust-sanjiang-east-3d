"""Compact on-the-wire representation of this generator's flat-shaded GLB.

The Blender export stays standard glTF 2.0. Sorted coordinates are stored as
deltas on a tenth-of-a-millimetre grid. Indices use difference coding. Normals
can be recovered from each triangle because hard edges already have separate
vertices. The corresponding unpacker lives in src/unpack.js.
"""
import gzip
import json
import struct
import numpy as np


def differences(values):
    flat = values.ravel().astype(np.int32)
    dv = np.diff(flat, prepend=np.int32(0))
    u = ((dv << 1) ^ (dv >> 31)).astype(np.uint32)
    # Interleave the bytes of unsigned LEB128 without a Python loop per vertex.
    planes = np.empty((len(u), 5), np.uint8)
    for i in range(5):
        planes[:,i] = (u & 127) | ((u >= 128).astype(np.uint8) * 128)
        u >>= 7
    present = np.ones(planes.shape, dtype=bool)
    present[:,1:] = planes[:,:-1] >= 128
    return planes[present].tobytes()


def fixed_positions(vertices):
    # Canonical positive zero and f32 rounding for exact reconstruction.
    return (np.rint(vertices.astype(np.float64) * 10000).astype(np.int32) / 10000).astype('<f4')


def flat_normals(positions,indices):
    abc = positions[indices.reshape(-1,3)].astype(np.float64)
    v = np.cross(abc[:,1]-abc[:,0],abc[:,2]-abc[:,0])
    length = np.sqrt(v[:,0]*v[:,0]+v[:,1]*v[:,1]+v[:,2]*v[:,2])
    unit = v / np.maximum(length,1e-20)[:,None]
    # Round in a deterministic direction in both JS and Python.
    normals = np.floor(unit*1e6+.5).astype(np.int32) / 1e6
    out = np.zeros_like(positions)
    # An index can be shared by several coplanar faces. The last face wins.
    out[indices] = np.repeat(normals,3,axis=0)
    return out.astype('<f4')


def pack(raw):
    info_len = struct.unpack_from('<I',raw,12)[0]
    info = json.loads(raw[20:20+info_len])
    start = 28+info_len
    packed = bytearray(b'JXE1')
    packed.extend(raw[:start])
    def read(index,dtype,stride):
        acc = info['accessors'][index]
        view = info['bufferViews'][acc['bufferView']]
        return np.frombuffer(raw,dtype=dtype,count=acc['count']*stride,offset=start+view['byteOffset'])
    for group in info['meshes'][0]['primitives']:
        ia = group['indices']
        indices = read(ia,'<u2' if info['accessors'][ia]['componentType']==5123 else '<u4',1)
        positions = read(group['attributes']['POSITION'],'<f4',3).reshape(-1,3)
        packed.extend(differences(indices))
        packed.extend(differences(np.rint(positions.astype(np.float64)*10000).astype(np.int32).T))
    return gzip.compress(packed,compresslevel=8,mtime=0)
