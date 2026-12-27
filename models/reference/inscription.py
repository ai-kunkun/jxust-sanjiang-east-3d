"""Recover the name stone texture and the original winding of the front face."""
from pathlib import Path
import bpy,json,argparse
from mathutils import Vector

def export(source,d):
    src=source/'Day.blend'
    bpy.ops.wm.read_factory_settings(use_empty=True)
    with bpy.data.libraries.load(str(src),link=False) as (lib,tgt):
        tgt.meshes=['地标原石 | 校名题刻']
    d.mkdir(parents=True,exist_ok=True)
    mesh=tgt.meshes[0]
    for name in ['inscription.png','relief.png']:
        im=bpy.data.images.get(name)
        if im and im.packed_file:
            print(name,im.size[:],im.colorspace_settings.name)
            (d/name).write_bytes(im.packed_file.data)
    uv=mesh.uv_layers.active
    print('Active UV',uv,len(mesh.vertices))
    if uv:
        active={}
        for f in mesh.polygons:
            if f.material_index:continue
            for i in f.loop_indices:
                vi=mesh.loops[i].vertex_index
                active[vi]=list(uv.data[i].uv)
        data=[[list(mesh.vertices[i].co),v] for i,v in active.items()]
        (d/'stone-uv.json').write_text(json.dumps(active))
        print('Samples',data[::max(1,len(data)//5)])
    for n in mesh.materials[0].node_tree.nodes:
        if n.type in ('MAPPING','TEX_COORD','TEX_IMAGE','UVMAP','ATTRIBUTE'):
            print(n.type,n.name,n.image.name if hasattr(n,'image') else '')
if __name__=='__main__':
    cli=argparse.ArgumentParser()
    cli.add_argument('source',type=Path)
    cli.add_argument('dest',type=Path)
    a=cli.parse_args()
    if a.source.resolve() in (a.dest.resolve(),*a.dest.resolve().parents):raise ValueError('Separate input and output')
    export(a.source,a.dest)
