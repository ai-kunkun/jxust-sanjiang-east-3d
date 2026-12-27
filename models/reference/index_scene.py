"""Read a local V08 package once, collecting bounds for fast per-camera filtering."""
import argparse
import json
import bpy
from mathutils import Vector
from pathlib import Path

def index(src,out):
    bpy.ops.wm.open_mainfile(filepath=str(src),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    names={o:c.name for c in bpy.data.collections for o in c.objects}
    rows=[];cams=[];rotations={}
    for ob in bpy.data.objects:
        if ob.type=='MESH':
            if ob.data.name.startswith(('阔叶','蒲葵','行道乔木','香樟','mesh.002')):
                rotations[ob.name]=[round(ob.matrix_world.to_euler().z,4),*[round(v,3) for v in ob.matrix_world.translation]]
            bb=[ob.matrix_world @ Vector(v) for v in ob.bound_box]
            bounds=[round(f(x),3) for x in zip(*bb) for f in (min,max)]
            rows.append([names.get(ob,''),ob.name,ob.data.name,len(ob.data.loop_triangles),bounds,ob.hide_render])
        if ob.type=='CAMERA':
            cams.append([ob.name,list(ob.matrix_world.translation),list(ob.matrix_world.to_quaternion()),ob.data.lens,ob.data.sensor_width])
    atlas=dict(cams=cams,obs=rows,rotations=rotations,world=scene.world.name,sun=[o.name for o in scene.objects if o.type=='LIGHT' and not o.hide_render],
               exposure=scene.view_settings.exposure,look=scene.view_settings.look,view=scene.view_settings.view_transform)
    print('Indexed',len(rows),'meshes,',len(cams),'cameras,',len(atlas['sun']),'lights')
    out.write_text(json.dumps(atlas,ensure_ascii=False))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('path',type=Path)
    p.add_argument('out',type=Path)
    args=p.parse_args()
    if args.out.suffix!='.json' or args.path.resolve().parent in args.out.resolve().parents:raise ValueError('Use a separate output folder')
    index(args.path.resolve(),args.out)
