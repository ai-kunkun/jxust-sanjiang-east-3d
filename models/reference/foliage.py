"""Retain V08 stems and palm meshes. Sample the foliage support for leaf sprays.
Run after nursery.py. Quantization and seeded sampling are deterministic.
"""
from pathlib import Path
import numpy as np
import json,argparse,gzip,shutil,struct
ROOT=Path(__file__).resolve().parents[2]

def encode(d,dest):
    records=json.loads((d/'nursery.json').read_text())
    raw=bytearray(b'JXT1')
    rng=np.random.default_rng(40530)
    for index,tree in enumerate(records):
        data=np.load(d/f'tree-{index}.npz')
        p=data['p'][:,[0,2,1]].copy()
        p[:,2]*=-1
        kind=data['k']
        faces=data['f']
        # The palms keep their full folded fronds, with the web canopy
        # applied only to the other species.
        palm=index>=8
        scan=index in (0,1,6)
        wood=(kind==0)|(kind>=2 if scan else False) if not palm else np.ones(len(faces),bool)
        # Cluster trunk vertices in centimetre-scale cells. Average the source
        # positions to preserve the centre of each tapered branch.
        factor=620 if palm else 226 if scan else 520
        k=kind[wood]
        f=faces[wood]
        coords=p[f.flatten()]
        code=np.round(coords*factor).astype('i8')
        keys=(code[:,0]+code[:,1]*4096+code[:,2]*4096**2)*16+np.repeat(k,3)
        vocab,inv=np.unique(keys,return_inverse=True)
        v=np.column_stack([np.bincount(inv,weights=col) for col in coords.T])/np.bincount(inv)[:,None]
        f=inv.reshape(-1,3)
        a,b,c=f.T
        f=f[(a!=b)&(a!=c)&(b!=c)]
        _,idx=np.unique(np.sort(f,axis=1),axis=0,return_index=True)
        f=f[np.sort(idx)]
        keep,rev=np.unique(f.flatten(),return_inverse=True)
        v=v[keep]
        f=rev.reshape(-1,3)
        material=(vocab[keep]%16)
        colors=np.asarray(tree['colors'])
        if scan:colors[:]=[.122,.08,.047]
        color=colors[material]
        isLeaf=(material>=2)&palm
        leaves=np.empty((0,3))
        if not palm:
            # Area-weighted samples retain the spatial envelope, including
            # naturally open crowns. Sprays get their own normal and movement.
            x,y,z=p[faces[~wood]].transpose(1,0,2)
            areas=np.linalg.norm(np.cross(y-x,z-x),axis=1).astype('f8')
            n=[3410,3430,3080,2840,3580,2820,3880,2300][index]
            pick=rng.choice(len(areas),size=n,p=areas/areas.sum())
            leaves=(x[pick]+y[pick]+z[pick])/3.
        # 2-byte coordinates are local to each tree, in units of 1/24000 height.
        assert len(v)<65535
        raw.extend(struct.pack('<fIII',tree.get('fraction',1.),len(v),len(f),len(leaves)))
        raw.extend(np.round(v.T*24000.).astype('<i2').tobytes())
        raw.extend(np.round(np.clip(color,0,1)*255.).astype('u1').tobytes())
        raw.extend(isLeaf.astype('u1').tobytes())
        raw.extend(f.astype('<u2').tobytes())
        raw.extend(np.round(leaves.T*24000.).astype('<i2').tobytes())
        print(index,len(v),'vertices',len(f),'triangles',len(leaves),'sprays')
    packed=gzip.compress(raw,compresslevel=8,mtime=0)
    (dest/'nursery.bin').write_bytes(packed)
    shutil.copyfile(d/'canopy.webp',dest/'canopy.webp')
    print('Encoded',len(packed),'bytes')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('intermediate',type=Path)
    cli.add_argument('--dest',type=Path,default=ROOT/'assets')
    a=cli.parse_args()
    encode(a.intermediate,a.dest)
