"""Read only East Garden's architectural meshes from a separately supplied V08 package.

Run with Python 3.13 and bpy 5.3.1. The private photo references, original .blend
files, texture library and third-party entourage are never copied to the project.
The intermediate folder can be discarded after pack.py.
"""
import argparse,json,bpy,re
from pathlib import Path
import numpy as np
from collections import defaultdict
from mathutils import Vector

def role(c,m):
    if c.startswith('31') or m.startswith('生活'):return 'skip'
    if m.startswith(('香樟','行道乔木','阔叶','蒲葵','mesh.002')):return 'tree'
    if m.startswith(('地被','水缘','整形灌木','绿篱','林床','岸草','自然草坡','狗牙','草坪 | 起伏','Plane.','Circle.')):return 'cover'
    if m.startswith(('中轴 • 线性排水','道路 • 分段路沿','宿舍区 | 沥青补缝')):return 'near'
    if m.startswith(('屋面 | 风井','校外 | 住宅单元','远景 • 屋面')):return 'city'
    if c.startswith(('41 ','23 ','20 ')) or m.startswith(('养护 |','棕榈树池','车筐','校园单车')):return 'near'
    if c.startswith(('15 ','14 ','18 ','21 ')):return 'street'
    if m.startswith(('赣南远景','周边道路','远山')):return 'skyline'
    return 'main'

def extract(root,idx,temp):
    source=root/'Day.blend'
    temp.mkdir(exist_ok=True,parents=True)
    meta=json.loads(idx.read_text())
    objects={n:(c,m,b) for c,n,m,_,b,h in meta['obs'] if not h and role(c,m)!='skip'}
    index=defaultdict(list)
    for name,(c,m,b) in objects.items():
        if role(c,m) not in ('tree','cover'):index[m].append(name)
    print('Reading',len(index),'mesh templates',sum(map(len,index.values())),'instances')
    keys=set(n for names in index.values() for n in names)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(source),link=False) as (lib,tgt):
        tgt.objects=[n for n in lib.objects if n in keys]
    for obj in tgt.objects:
        if obj is not None:bpy.context.scene.collection.objects.link(obj)
    bpy.context.view_layer.update()
    mats={m.name:[round(float(c),5) for c in m.diffuse_color[:3]] for m in bpy.data.materials}
    data=[]
    for j,(meshname,names) in enumerate(sorted(index.items())):
        obj=bpy.data.objects[names[0]]
        c,m,b=objects[obj.name]
        mesh=obj.data
        p=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',p.ravel())
        n=len(mesh.loop_triangles)
        if n==0:continue
        f=np.empty((n,3),np.int32);k=np.empty(n,np.int32)
        mesh.loop_triangles.foreach_get('vertices',f.ravel())
        mesh.loop_triangles.foreach_get('material_index',k)
        ids=[ma.name if ma else '' for ma in mesh.materials] or ['']
        if not all(re.match(r'(?:[0-9]+|书脊 0[0-4]$|幕墙 \| 可透视 · 17)',ids[i]) for i in np.unique(k)):
            print('Excluded material outside architectural palette:',m, set(ids[i] for i in np.unique(k)))
            continue
        poses=[]
        for key in names:
            ob=bpy.data.objects[key]
            poses.append(np.array(ob.matrix_world,dtype=np.float64)[:3])
        np.savez(temp/f'mesh-{j}.npz',p=p,f=f,k=k,poses=poses)
        data.append(dict(id=j,name=m,objects=names,collection=c,role=role(c,m),ids=ids,n=n))
    print(len(data),'written',sum(i['n'] for i in data),'triangles')
    (temp/'scene.json').write_text(json.dumps(dict(mats=mats,meshes=data),ensure_ascii=False))
    # Only the specifically attributed CC0 materials, as GPU texture inputs.
    allowed=['grass_ground_Diffuse.jpg','leafy_grass_Diffuse.jpg','grey_roof_tiles_Diffuse.jpg','concrete_tile_facade_Diffuse.jpg',
        'granite_tile_Diffuse.jpg','palm_bark_Diffuse.jpg','japanese_camphor_bark_Diffuse.jpg',
        'V07 · worn_asphalt_Diffuse','V07 · rectangular_paving_Diffuse','V07 · concrete_wall_008_Diffuse',
        'V07 · granite_tile_03_Diffuse','V07 · granite_tile_04_Diffuse','V07 · sandstone_blocks_08_Diffuse']
    missing=set(allowed)-set(bpy.data.images.keys())
    if missing:
        with bpy.data.libraries.load(str(source),link=False) as (lib,tgt):
            tgt.images=[n for n in lib.images if n in missing]
    import hashlib
    for name in allowed:
        img=bpy.data.images.get(name)
        if img and img.packed_file:
            stem=name.replace('V07 · ','').replace('_Diffuse','').split('.')[0]
            data=img.packed_file.data
            print(stem,len(data),hashlib.md5(data).hexdigest())
            (temp/(stem+'.jpg')).write_bytes(data)
    plants=[]
    for n,(c,m,b) in objects.items():
        kind=role(c,m)
        if kind in ('tree','cover'):plants.append([m,b,meta.get('rotations',{}).get(n)])
    (temp/'plants.json').write_text(json.dumps(plants,ensure_ascii=False))

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    for name in ('source','index','intermediate'):cli.add_argument(name,type=Path)
    a=cli.parse_args()
    extract(a.source.resolve(),a.index.resolve(),a.intermediate.resolve())
