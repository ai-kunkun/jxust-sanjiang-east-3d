"""Read-only Cycles re-renderer for the separate JXUST-East-V08 collaboration package.
Use CPython 3.13 + bpy 5.3.1. No source files are modified. Output paths must be separate.
"""
from pathlib import Path
import bpy
from mathutils import Vector
from math import tan,radians
import argparse,time,json

def devices(request):
    p=bpy.context.preferences.addons['cycles'].preferences
    if request=='CPU':return 'CPU'
    p.refresh_devices()
    if request=='AUTO':
        request=next((api for api in ('METAL','OPTIX','CUDA','HIP') if any(d.type==api for d in p.devices)),'CPU')
        if request=='CPU':return 'CPU'
    p.compute_device_type=request
    p.refresh_devices()
    for device in p.devices:device.use=device.type==request
    assert any(d.use for d in p.devices), 'Selected Cycles backend unavailable'
    print('Using',request, [d.name for d in p.devices if d.use],flush=True)
    return 'GPU'

def cut_for_camera(source,index,shot,view_range=300):
    """Use indexed bounds before importing geometry. Leave room for contact shadows."""
    from mathutils import Quaternion
    rows=json.loads(index.read_text())
    camera=next(item for item in rows['cams'] if item[0].startswith(shot+' '))
    name,xyz,rot,lens,sensor=camera
    keep={name,*rows.get('sun',[])}
    inv=Quaternion(rot).inverted()
    eye=Vector(xyz); slope=sensor/(lens*2)
    unique=set()
    treetops=0
    for collection,obj,mesh,count,b,hidden in rows['obs']:
        if hidden or collection.startswith('31'):continue
        x0,x1,y0,y1,z0,z1=b
        dim=Vector([x1-x0,y1-y0,z1-z0])
        cen=Vector([(x0+x1)/2,(y0+y1)/2,(z0+z1)/2])
        delta=cen-eye
        dist=delta.length
        radius=.51*dim.length
        x,y,z=inv @ delta
        margin=2.65+radius*1.64
        core=collection.startswith(('01 ','03 ','20 ','16 '))
        canopy=mesh.startswith(('香樟 ·','行道乔木 |','阔叶 |','蒲葵 |'))
        aerial=eye.z>95
        if canopy and aerial:
            if z<margin and abs(x)<-z*(slope+.014)+margin and abs(y)<-z*(slope*.563+.045)+margin and dist-radius<max(view_range,1150):
                keep.add(obj);unique.add(mesh);treetops+=1
            continue
        if not core:
            if z>margin or abs(x)>-z*(slope+.063)+margin or abs(y)>-z*(slope*.563+.12)+margin:continue
            if dist-radius>view_range:continue
            if dim.length<.96 and dist>61:continue
            if dim.length<2.73 and dist>139:continue
            if dim.length<9 and dist>217 and not canopy:continue
            # Culling must be relative to the camera, never to the library origin.
            # Very distant details are suppressed only in aerial views.
            if aerial and dist>290:
                if count>180000 and radius<42:continue
                if count>48000 and max(dim)<22:continue
                if max(dim)<4.5:continue
        elif collection.startswith('16 ') and max(dim)<200:continue
        # Far foliage uses the neighbouring lower-complexity trees.
        if count>290000 and dist>142 and radius<24:continue
        if aerial and collection.startswith(('41 ','23 ','20 ')) and dist>242 and max(dim)<16:continue
        keep.add(obj);unique.add(mesh)
    print('Aerial tree instances',treetops,flush=True)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene
    data=bpy.data
    with data.libraries.load(str(source),link=False) as (src, dst):
        if 'sun' not in rows:
            keep.update(set(src.objects)-set(o[1] for o in rows['obs'])-set(c[0] for c in rows['cams']))
        dst.objects=[n for n in src.objects if n in keep]
        dst.worlds=[rows.get('world',src.worlds[0])]
    sc.world=dst.worlds[0]
    for obj in dst.objects:
        if obj is not None:sc.collection.objects.link(obj)
    sc.view_settings.view_transform=rows.get('view','AgX')
    sc.view_settings.look=rows.get('look','AgX - Medium High Contrast')
    sc.view_settings.exposure=rows.get('exposure',0.)
    bpy.context.view_layer.update()
    print('Imported',len(sc.objects),'objects',len(unique),'shared meshes',len(bpy.data.images),'images',flush=True)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('path',type=Path)
    parser.add_argument('out',type=Path)
    parser.add_argument('--edition',choices=['Day','Dusk'],default='Day')
    parser.add_argument('--shots',nargs='+',default=['A01'])
    parser.add_argument('--width',type=int,default=1920)
    parser.add_argument('--samples',type=int,default=64)
    parser.add_argument('--threads',type=int,default=6)
    parser.add_argument('--device',default='AUTO')
    parser.add_argument('--index',type=Path,help='Preselect visible objects via index_scene.py')
    parser.add_argument('--radius',type=float,default=335)
    parser.add_argument('--crop',action='store_true',help='Cull out-of-frame planting for limited memory')
    parser.add_argument('--full',action='store_true',help='Original texture filtering and bounce settings')
    parser.add_argument('--retain-extras',action='store_true',help='For local checks only, keep the extra people and cars')
    args=parser.parse_args()
    root=args.path.resolve()
    out=args.out.resolve()
    if root==out or root in out.parents:raise ValueError('Choose output outside the source folder')
    out.mkdir(parents=True,exist_ok=True)
    start=time.monotonic()
    source=root/(args.edition+'.blend')
    if args.index:
        assert len(args.shots)==1 and not args.retain_extras
        cut_for_camera(source,args.index,args.shots[0],args.radius)
    else:
        bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    sc=bpy.context.scene
    print('Loaded',len(sc.objects),'in',time.monotonic()-start,flush=True)
    for marker in list(sc.timeline_markers):sc.timeline_markers.remove(marker)
    sc.render.engine='CYCLES'
    sc.cycles.device=devices(args.device.upper())
    sc.render.threads_mode='FIXED'
    sc.render.threads=args.threads
    sc.cycles.samples=args.samples
    sc.cycles.use_denoising=True
    sc.cycles.use_adaptive_sampling=True
    sc.cycles.adaptive_threshold=.014 if args.samples>=48 else .03
    sc.cycles.adaptive_min_samples=min(12,max(2,args.samples//5))
    sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'
    sc.render.image_settings.color_mode='RGB'
    sc.render.image_settings.color_depth='8'
    sc.render.image_settings.compression=24
    sc.render.use_compositing=False
    sc.render.use_sequencer=False
    sc.render.use_persistent_data=False
    if not args.full:
        sc.render.use_simplify=True
        sc.render.simplify_subdivision_render=0
        sc.cycles.texture_limit_render='1024'
        sc.cycles.max_bounces=5
        sc.cycles.diffuse_bounces=2
        sc.cycles.glossy_bounces=2
        sc.cycles.transmission_bounces=4
        sc.cycles.transparent_max_bounces=9
    cameras={o.name.split(' ')[0]:o for o in sc.objects if o.type=='CAMERA'}
    if not args.retain_extras:
        for coll in bpy.data.collections:
            if coll.name.startswith('31'):coll.hide_render=True
    seed=[]
    if args.crop:
        print('Indexing plants',flush=True)
        for obj in bpy.data.objects:
            if obj.type!='MESH' or obj.hide_render:continue
            if max(obj.dimensions)>30:continue
            center=obj.matrix_world @ ((Vector(obj.bound_box[0])+Vector(obj.bound_box[6]))*.5)
            seed.append((obj,center,.56*obj.dimensions.length))
    print("Short objects",len(seed),flush=True)
    for shot in args.shots:
        sc.camera=cam=cameras[shot]
        sc.render.resolution_x=args.width
        sc.render.resolution_y=round(args.width*9/16)
        if seed:
            tr=cam.matrix_world.inverted()
            slope=cam.data.sensor_width*.5/cam.data.lens
            total=0
            discard=[]
            for obj,center,radius in seed:
                x,y,z=tr @ center
                spare=radius*1.66+min(21,3.75+radius*2.34)
                hide=z>spare or abs(x)>-z*(slope+.1)+spare or abs(y)>-z*(slope*.5625+.095)+spare
                if len(args.shots)==1:
                    if hide:discard.append(obj)
                elif obj.hide_render!=hide:obj.hide_render=hide
                total+=hide
            if discard:
                bpy.data.batch_remove(ids=discard)
                bpy.data.orphans_purge(do_local_ids=True,do_linked_ids=False,do_recursive=True)
            print('Frustum culled',total,flush=True)
        target=out/(args.edition+'-'+shot)
        sc.render.filepath=str(target)+'.png'
        begin=time.monotonic()
        print('Ready',cam.name,'after',round(begin-start,2),flush=True)
        bpy.ops.render.render(write_still=True)
        elapsed=round(time.monotonic()-begin,3)
        print('Saved',target.name,'time',elapsed,flush=True)
        result=dict(edition=args.edition,camera=cam.name,width=args.width,height=sc.render.resolution_y,
                    transform=[list(r) for r in cam.matrix_world],lens=cam.data.lens,sensor=cam.data.sensor_width,
                    version=bpy.app.version_string,device=sc.cycles.device,seconds=elapsed,samples=args.samples,crop=bool(args.crop or args.index),full=args.full)
        target.with_suffix('.json').write_text(json.dumps(result,indent=2,ensure_ascii=False))

if __name__=='__main__':main()
