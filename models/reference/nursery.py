"""Bake render levels of detail from the existing V08 plants, with Blender/Cycles.
Input: read-only V08 directory. All generated files are written to the output folder.
Run with Python 3.13 and bpy 5.3.1, matching extract.py.
"""
from pathlib import Path
import argparse,math,json,bpy
import numpy as np
from mathutils import Matrix,Vector

NAMES=[
 '行道乔木 | 受光偏冠 0','行道乔木 | 受光偏冠 2','阔叶 | 香樟 00',
 '阔叶 | 朴树 03','阔叶 | 垂枝 02','阔叶 | 窄冠乔木 05',
 'mesh.002','香樟 · 枝叶变体 1',
 '蒲葵 | 褶扇与下垂老叶 00','蒲葵 | 褶扇与下垂老叶 01',
 '蒲葵 | 褶扇与下垂老叶 02','蒲葵 | 褶扇与下垂老叶 03'
]
def inventory(root,temp,render=True,samples=10):
    src=root/'Day.blend'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(src),link=False) as (lib,tgt):
        missing=set(NAMES)-set(lib.meshes)
        if missing:raise ValueError(missing)
        tgt.meshes=NAMES[:]
    info=[]
    sc=bpy.context.scene
    for i,mesh in enumerate(tgt.meshes):
        p=np.empty((len(mesh.vertices),3),np.float32)
        mesh.vertices.foreach_get('co',p.ravel())
        lo=p.min(0);hi=p.max(0)
        # Keep the local trunk axis. Normalize to the true crown height.
        base=np.array([0.,0.,lo[2]])
        if not np.all((lo[:2]<=0)&(hi[:2]>=0)):
            base[:2]=p[p[:,2]<lo[2]+.04*(hi[2]-lo[2]),:2].mean(0)
        scale=float(hi[2]-lo[2])
        p=((p-base)/scale).astype('f4')
        n=len(mesh.loop_triangles)
        f=np.empty((n,3),np.int32)
        k=np.empty(n,np.int32)
        mesh.loop_triangles.foreach_get('vertices',f.ravel())
        mesh.loop_triangles.foreach_get('material_index',k)
        mats=[m.name for m in mesh.materials if m]
        colors=[list(m.diffuse_color[:3]) for m in mesh.materials if m]
        print(i,mesh.name,len(p),n,lo,hi,scale)
        print(list(zip(mats,np.bincount(k).tolist())),flush=True)
        np.savez(temp/f'tree-{i}.npz',p=p,f=f,k=k)
        info.append(dict(name=mesh.name,colors=colors,materials=mats))
        if i>=8:continue
        # The front and right views use the same root. Keep 4% padding and
        # preserve the exact height ratio if a spreading crown is extra wide.
        fraction=min(.901,.463/max(abs(p[:,:2].min()),p[:,:2].max()))
        info[-1]['fraction']=float(fraction)
        for side in range(2):
            frame=i*2+side
            x=(frame%4-1.5)*12
            z=(1.5-frame//4)*12
            obj=bpy.data.objects.new('Plant %02d, view %d'%(i,side),mesh)
            sc.collection.objects.link(obj)
            # Stagger rows in depth so the trees do not cast shadows on neighbours.
            obj.matrix_world=(Matrix.Translation((x,0,z-6*fraction)) @
                Matrix.Rotation(-math.pi/2*side,4,'Z') @ Matrix.Scale(12*fraction/scale,4) @ Matrix.Translation(-Vector(base)))
    (temp/'nursery.json').write_text(json.dumps(info,ensure_ascii=False))
    if not render:return
    sky=bpy.data.worlds.new('Soft daylight')
    sky.use_nodes=True
    sky.node_tree.nodes['Background'].inputs[0].default_value=(.74,.81,1.,1.)
    sky.node_tree.nodes['Background'].inputs[1].default_value=1.32
    sc.world=sky
    lamp=bpy.data.lights.new('May sunshine','SUN')
    lamp.energy=3.05;lamp.color=(1.,.935,.818);lamp.angle=.29
    sun=bpy.data.objects.new('Sun',lamp)
    sun.rotation_euler=Vector((.26,1.,-.91)).to_track_quat('-Z','Y').to_euler()
    sc.collection.objects.link(sun)
    lens=bpy.data.cameras.new('Orthographic, 4 x 4')
    lens.type='ORTHO';lens.ortho_scale=48.
    shot=bpy.data.objects.new('View',lens)
    shot.location=(0,-60,0);shot.rotation_euler=(math.pi/2,0,0)
    sc.collection.objects.link(shot);sc.camera=shot
    sc.render.engine='CYCLES';sc.cycles.device='CPU'
    sc.render.threads_mode='FIXED';sc.render.threads=4
    sc.cycles.samples=samples;sc.cycles.use_adaptive_sampling=True
    sc.cycles.use_denoising=False
    sc.cycles.max_bounces=2;sc.cycles.diffuse_bounces=1;sc.cycles.transparent_max_bounces=12
    sc.render.film_transparent=True
    sc.render.resolution_x=sc.render.resolution_y=2048
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='WEBP'
    sc.render.image_settings.color_mode='RGBA'
    sc.render.image_settings.quality=86
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    sc.render.filepath=str(temp/'canopy.webp')
    bpy.ops.render.render(write_still=True)

if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('output',type=Path)
    cli.add_argument('--samples',type=int,default=10)
    cli.add_argument('--extract-only',action='store_true')
    a=cli.parse_args()
    if a.output.resolve()==a.source.resolve() or a.source.resolve() in a.output.resolve().parents:raise ValueError('Separate input and output paths')
    a.output.mkdir(parents=True,exist_ok=True)
    inventory(a.source.resolve(),a.output.resolve(),not a.extract_only,a.samples)
