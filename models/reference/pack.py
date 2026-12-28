"""Compile the regional V08 meshes for the optional WebGL detailed scene.

Per-mesh delta coded positions and locally reindexed triangles. Repeated buildings,
windows and street furniture carry one geometry and affine placements in metres.
No external libraries, bitmaps or personally identifiable paths are serialized.
"""
from pathlib import Path
from math import atan,sqrt,degrees
import planting
import courtyard
from photo_details import additional,remove_hung_canopy,restore_lawn
import json,struct,gzip,collections,argparse,hashlib
import numpy as np

ROOT=Path(__file__).resolve().parents[2]

def label(name):
    n=name.split(' ')[0]
    if name.startswith('幕墙 | 可透视'):return 8
    if n=='93':
        if '朱砂' in name:return 13
        if '黑金砂' in name:return 20
        if '花境' in name:return 2
    if '灯罩' in name or '泛光灯' in name or '投光灯' in name:return 9
    if '玻璃' in name and n not in ('09','20','79'):return 8
    if '草坪' in name:return 1
    if '山林' in name or '山脊' in name:return 15
    tags={1:'07',2:'39',3:'24',4:'02 40 83 95',5:'05 06',6:'08',7:'03 23 85',
          8:'04 17B 56 64 81',9:'28 58 90',10:'12 13 71 72 73 74 75',11:'09 20 70',
          12:'33',13:'15 16 32',14:'14 18 37 52 60',17:'46',18:'47',19:'01 82',22:'25'}
    return next((i for i,s in tags.items() if n in s.split()),0)

def camera_angles(cams):
    # Blender camera local axes are +X right, +Y up and -Z forward.
    rows=[]
    for caption,p,rot,lens,sensor in cams:
        key=caption.split()[0]
        if len(key)!=3 or key[0] not in 'ABCDE' or not key[1:].isdigit():continue
        w,x,y,z=rot
        q=[(x-w)/sqrt(2),(y+z)/sqrt(2),(z-y)/sqrt(2),(w+x)/sqrt(2)]
        rows.append([key,caption.split('|')[-1].strip().replace(' • ',' · '),
                     [round(v,4) for v in [p[0],p[2],-p[1]]],
                     [round(v,7) for v in q],round(degrees(2*atan(.5625*sensor/(2*lens))),5)])
    return rows

def vegetation(plants):
    tree=[]; cover=[]
    names=collections.Counter()
    for j,(mesh,b,pose) in enumerate(plants):
        left,right,bottom,top,low,high=b
        x,z=(left+right)*.5,-(bottom+top)*.5
        h=high-low; w=.5*(right-left+top-bottom)
        seed=(j*1103515245+4231)%65521
        if mesh.startswith(('阔叶','蒲葵','行道乔木','香樟','mesh.002')):
            if h<1 or abs(x)>1670 or abs(z)>1530:continue
            if pose:
                a,u,v,y=pose
                if left<u<right and bottom<v<top:x,z=u,-v
                seed=int(round(a*100))%628+628*(seed%96)
            k=2 if '蒲葵' in mesh else 3 if '窄冠' in mesh else (1 if '垂枝' in mesh or '朴树' in mesh else 0)
            far=max(abs(x),abs(z))>710
            # Real nursery rows and surrounding woodland use different levels of detail.
            if far and j%3==0:continue
            form=(8+int(mesh[-1]) if k==2 else 5 if k==3 else 4 if '垂枝' in mesh else 3 if '朴树' in mesh else
                  7 if mesh.startswith('香樟') else 6 if mesh=='mesh.002' else int(mesh[-1])//2 if mesh.startswith('行道乔木') else 2)
            tree.append([round(x,2),round(z,2),round(h,2),k,seed,round(w,2),round(low,2),form])
        else:
            if abs(x)>829 or abs(z)>833:continue
            compact=mesh.startswith(('自然','地被','林床','草坪','狗牙','Circle','草地'))
            if compact and seed%4:continue
            kind=3 if compact else 2 if mesh.startswith(('水缘','岸草')) else 1 if '绿篱' in mesh else 0
            if kind==0 and seed%13==0:kind=4
            cover.append([round(x,2),round(z,2),round(min(h,4.2),2),round(min(w,5.4),2),kind,round(low,2)])
    return tree,cover

def quant(x,scale=1000):return np.rint(x*scale).astype('<i4')
def delta(out,values):
    v=np.asarray(values,dtype='<i4').ravel()
    # Byte planes let deflate reuse high, often zero, components.
    d=np.diff(v,prepend=np.int32(0)).astype('<i4')
    folded=(d<<1)^(d>>31)
    out.extend(folded.view('u1').reshape(-1,4).T.tobytes())

def ridgelines(name,p,f,k):
    # V08 has two regular annuli of terrain. At campus distance a 4th sample
    # along the arc and every 3rd ring retain the ridge without 300k faces.
    rings,width,skip,step=(91,1536,4,4) if '双层分水岭' in name else (38,450,2,3)
    if len(p)!=rings*width or len(np.unique(k))!=1:return p,f,k
    q=p.reshape(rings,width,3)
    rows=sorted(set([*range(0,rings,step),rings-1]))
    q=q[rows,::skip,:]
    nl,nw=q.shape[:2]
    a=np.arange((nl-1)*nw).reshape(nl-1,nw)
    b=np.roll(a,-1,axis=1)
    f=np.stack([a,a+nw,b+nw,a,b+nw,b],axis=-1).reshape(-1,3)
    return q.reshape(-1,3),f,np.full(len(f),k[0])

def sections(local,role,p,f,water,poses):
    # Split meshes which span the whole site into cullable tiles. Each triangle
    # belongs to exactly one batch. Contiguous buildings keep their shared LOD.
    patch=next((s for key,s in {'分段路沿':101,'线性排水':82,'沥青补缝':84,
                  '临水步道':128,'湖岸 •':128,'养护 | 三脚撑':112,'校外 | 桥面':265}.items() if key in local),None)
    if patch and not len(poses):
        centres=p[f].mean(axis=1)[:,[0,2]]
        labels=np.floor(centres/patch).astype('i4')
        label=labels[:,0]*1000+labels[:,1]
        for idx in np.unique(label):
            yield False,label==idx
        return
    for wet in ([True,False] if water.any() else [False]):
        yield wet,water==wet

def pack(temp,idx,source,destination):
    palette=[]
    meta=json.loads((temp/'scene.json').read_text())
    rows=json.loads(idx.read_text())
    plants=json.loads((temp/'plants.json').read_text())
    trees,beds=vegetation(plants)
    restore_lawn(trees,beds)
    route=json.loads((source/'Flight/route.json').read_text())
    info={'cameras':camera_angles(rows['cams']),'trees':trees,'cover':beds,
          'shots':[[f['title'],f['lens'],f['season'],f['start'],f['count']] for f in route['shots']],
          'fps':route['fps'],'trajectory':[[round(v,4) for v in a] for a in route['frames']]}
    meshes=[]
    body=bytearray()
    rows=sorted(meta['meshes'],key=lambda it:it['id'])
    skyline=courtyard.skyline(temp,rows)
    rows.extend({**cfg,'build':fn} for cfg,fn in additional()+planting.rows(trees)+courtyard.rows())
    for d in rows:
        if 'build' in d:
            p,f,k,poses=d['build']()
        else:
            with np.load(temp/('mesh-%s.npz'%d['id'])) as data:
                p=data['p'];f=data['f'];k=data['k'];poses=data['poses']
        local=d['name']
        if d.get('id') in skyline:poses=skyline[d['id']]
        # Offset coplanar waterproofing from its concrete backing. At some
        # junctions a straight ribbon ends directly under the ring-road arc.
        # Two to four millimetres prevent Cycles self-shadow and WebGL flicker.
        if local.startswith('悯农堂 | 外廊'):
            for j,tag in enumerate(d['ids']):
                if tag.startswith('85 '):p[np.unique(f[k==j]),2]+=.003
        if local.startswith('金缘大道 •'):
            lengths=np.ptp(p[f,:2],axis=1)
            for axis in (0,1):
                ribbon=np.max(lengths,axis=1)>98
                mask=ribbon & (np.argmax(lengths,axis=1)==axis) & (p[f,2].max(1)<.266)
                p[np.unique(f[mask]),2]-=.002*(axis+1)
        if local.startswith('冶金广场 | 环形分缝'):
            f,k=planting.paving(p,f,k,d['ids'])
        if local.startswith('阅道楼 | 幕墙连廊'):
            f,k=remove_hung_canopy(p,f,k,d['ids'])
        if '双层分水岭' in local or '连续山脊' in local:p,f,k=ridgelines(local,p,f,k)
        # Use two elevations for street props and work near ground, not the literal
        # reflective tops of the thick terrain or opaque underwater mesh.
        ids=[]
        for key in d['ids']:
            if key not in palette:palette.append(key)
            ids.append(palette.index(key))
        # Transform local Blender coordinates to Three.js, including local matrices.
        R=np.array([[1,0,0],[0,0,1],[0,-1,0]],np.float64)
        p=p@R.T
        poses=R@poses
        poses[:,:,:3]=poses[:,:,:3]@R.T
        if len(poses)==1:
            p=p@poses[0,:,:3].T+poses[0,:,3]
            poses=[]
        courtyard.refit(local,p)
        palette_id=np.array(ids,dtype='u1')[k]
        water=np.array([d['ids'][i].startswith('09 ') for i in range(len(ids))])[k]
        for wet,mask in sections(local,d['role'],p,f,water,poses):
            faces=f[mask];mt=palette_id[mask]
            if len(faces)<1:continue
            # Finely modelled features can be suppressed by distance, from the end.
            vec=p[faces]
            lengths=np.linalg.norm(np.cross(vec[:,1]-vec[:,0],vec[:,2]-vec[:,0]),axis=1)
            tiers=np.where(lengths>.65,2,np.where(lengths>.059,1,0))
            if local.startswith('校外 | 住宅单元'):
                # Distant context preserves the shell and the front of each
                # window. Cull the very thin side faces and balcony rails.
                tiers=np.where(lengths>3.5,2,np.where(lengths>.65,1,0))
            order=np.argsort(-tiers,kind='stable')
            medium=int(np.sum(tiers>0)); distant=int(np.sum(tiers>1))
            faces=faces[order];mt=mt[order]
            # Material discontinuities split the vertices. Flat face normals are
            # reconstructed after projection, allowing corner positions to be shared.
            vid=faces.astype(np.int64)*256+mt[:,None]
            ids2,inv=np.unique(vid.ravel(),return_inverse=True)
            q=quant(p[ids2//256])
            for axis in range(3):delta(body,q[:,axis])
            body.extend((ids2%256).astype('u1').tobytes())
            delta(body,inv)
            if len(poses):body.extend(np.array(poses,dtype='<f4').tobytes())
            meshes.append([local,'water' if wet else d['role'],len(q),len(faces),len(poses),medium,distant])
    assert len(palette)<256
    info['palette']=[[name,label(name),meta['mats'].get(name,[.14,.13,.115])] for name in palette]
    info['meshes']=meshes
    desc=json.dumps(info,ensure_ascii=False,separators=(',',':')).encode()
    stream=struct.pack('<4sI',b'JXA1',len(desc))+desc+body
    dest=gzip.compress(stream,compresslevel=7,mtime=0)
    destination.write_bytes(dest)
    print('pack',len(desc),len(body),'gzip',len(dest),'bytes')
    print(len(trees),'trees',len(beds),'plants',len(meshes),'batches',len(palette),'materials')
    print('positions',sum(x[2] for x in meshes),'faces',sum(x[3] for x in meshes),'instances',sum(max(1,x[4]) for x in meshes))
    print('sha256',hashlib.sha256(dest).hexdigest())
    (temp/'layout.json').write_text(json.dumps(info,ensure_ascii=False))
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('source','index','intermediate'):cli.add_argument(name,type=Path)
    cli.add_argument('--out',type=Path,default=ROOT/'assets/atelier.bin')
    a=cli.parse_args()
    pack(a.intermediate,a.index,a.source,a.out)
