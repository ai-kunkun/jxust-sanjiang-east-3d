"""Build an editable Blender scene, web GLB, and optional Cycles proof images.
Run with CPython+bpy in a clean process. Never run on an unsaved interactive file.
"""
import argparse,sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from assemble import *
from export import export_glb,linear
from environment import bake,daylight
import bpy
from mathutils import Vector

def parse():
    a=argparse.ArgumentParser()
    a.add_argument('--renders',nargs='*',default=[])
    a.add_argument('--width',type=int,default=1280)
    a.add_argument('--samples',type=int,default=12)
    a.add_argument('--out',type=Path,default=ROOT/'validation'/'cycles')
    a.add_argument('--reopen',action='store_true')
    a.add_argument('--web-only',action='store_true')
    args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    return a.parse_args(args)
opts=parse()
project=ROOT/'models/Sanjiang-East.blend'
cameras=json.loads((ROOT/'data/cameras.json').read_text())
collections={}
materials={}
def collection(name):
    if name not in collections:
        c=bpy.data.collections.new(name)
        bpy.context.scene.collection.children.link(c)
        collections[name]=c
    return collections[name]

def material(name):
    if name in materials:return materials[name]
    m=bpy.data.materials.new(name)
    materials[name]=m
    m.use_nodes=True
    color=linear(colors[name])
    m.diffuse_color=(*color,1)
    bs=m.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=m.diffuse_color
    bs.inputs['Roughness'].default_value=.81
    if name in ('skyHill','hill'):
        bs.inputs['Emission Color'].default_value=(*linear('aaddff'),1)
        bs.inputs['Emission Strength'].default_value=.36 if name=='hill' else .58
        bs.inputs['Base Color'].default_value=(*[v*.35 for v in color],1)
    if name in ['glass','pane','greenGlass','pool','curtain','water','steel','silver','rail']:
        bs.inputs['Metallic'].default_value=.34
        bs.inputs['Roughness'].default_value=.14 if name=='water' else .28
    if name in ('stone','mortar','paving','lawn','grass','water','slate','sand','asphalt','leaf','hedge','bark'):
        nodes=m.node_tree.nodes;links=m.node_tree.links
        tex=nodes.new('ShaderNodeTexCoord');tex.location=(-900,-40)
        noise=nodes.new('ShaderNodeTexNoise');noise.location=(-680,10)
        noise.inputs['Scale'].default_value=2.2 if name in ('leaf','grass') else 5.4 if name=='stone' else 7.9
        noise.inputs['Detail'].default_value=5
        noise.inputs['Roughness'].default_value=.72
        links.new(tex.outputs['Object'],noise.inputs['Vector'])
        ramp=nodes.new('ShaderNodeValToRGB');ramp.location=(-430,170)
        rough=name in ('stone','leaf','grass','hedge','lawn')
        for el,mult,p in zip(ramp.color_ramp.elements,[.48 if rough else .77,1.48 if rough else 1.1],[.25,.72]):
            el.position=p;el.color=(*[v*mult for v in color],1)
        links.new(noise.outputs['Fac'],ramp.inputs['Fac'])
        links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        bump=nodes.new('ShaderNodeBump');bump.location=(-290,-130)
        bump.inputs['Distance'].default_value=.023 if name=='water' else .044
        bump.inputs['Strength'].default_value=.25 if name!='stone' else .71
        links.new(noise.outputs['Fac'],bump.inputs['Height'])
        links.new(bump.outputs[0],bs.inputs['Normal'])
    return m
def mesh_from(name,batches):
    verts={};faces=[];slots=[];names=[]
    for mat,polygons in batches.items():
        index=len(names)
        names.append(mat)
        for polygon in polygons:
            face_ids=[]
            for x,z,y in polygon:
                pt=(round(float(x),5),round(float(-z),5),round(float(y),5))
                k=verts.setdefault(pt,len(verts))
                if k not in face_ids:face_ids.append(k)
            if len(face_ids)>=3:
                faces.append(face_ids);slots.append(index)
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(list(verts),[],faces)
    for m in names:mesh.materials.append(material(m))
    mesh.polygons.foreach_set('material_index',np.asarray(slots,dtype=np.int32))
    mesh.update()
    return mesh
def tree_mesh(k):
    section('templates/'+str(k))
    r=random.Random(57+k)
    if k==2:
        post('bark',0,0,0,.023,.82,7,.014)
        for j in range(27):
            a=j*2.4;l=r.uniform(.23,.45)
            def v(t,u):return(l*t*cos(a)-u*sin(a),l*t*sin(a)+u*cos(a),.82+sin(pi*t)*.122-t*(.28 if j%3 else -.09))
            for i in range(5):
                p=i/5;q=(i+1)/5
                face('leaf'if j%3 else 'hedge',[v(p,-.016),v(q,-.015),v(q,.015),v(p,.016)])
    elif k==3:
        post('bark',0,0,0,.018,.55,5,.009)
        for j in range(5):post('bush'if j%2 else 'hedge',0,0,.21+.123*j,.23-j*.025,.29,9,.025)
    else:
        post('bark',0,0,0,.021,.68,7,.011)
        for j in range(13):
            a=j*2.4;d=r.uniform(.06,.27);h=.57+(j/13)*.3
            x,z=d*cos(a),d*sin(a)
            if j<7:segment('bark',(0,0,.35),(x,z,h),.011,4,.005)
            oval(r.choice(['leaf','hedge','shrub'] if k==0 else ['leaf','leaf','shrub']),x,z,h,
                r.uniform(.22,.36),r.uniform(.19,.37),r.uniform(.21,.39),7,4)
            for m in range(14):
                xx=x+r.uniform(-.14,.14);zz=z+r.uniform(-.14,.14);yy=h+r.uniform(-.12,.12)
                oval(r.choice(['leaf','hedge','shrub']),xx,zz,yy,.106,.124,.114,4,2)
    g=parts.pop('templates/'+str(k))
    return mesh_from('Linked tree '+str(k),g)
def put_trees():
    meshes=[tree_mesh(i) for i in range(4)]
    c=collection('11 植被 · Linked trees')
    for i,(x,z,h,k,seed) in enumerate(site['trees']):
        ob=bpy.data.objects.new(f'Tree.{i:04}',meshes[k]);ob.location=(x,-z,0)
        scale=.85+(seed%301)*.001
        ob.scale=(h*scale,h*scale,h);ob.rotation_euler.z=seed%628/100
        c.objects.link(ob)

def put_beds():
    """Linked meshes also used for close-up Cycles reference shots."""
    c=collection('11 低矮植被与水草')
    variants=[]
    for k in range(4):
        name='templates/cover'+str(k)
        section(name)
        r=random.Random(3800+k)
        if k<2:
            for j in range(16):
                a=j*2.4;d=r.uniform(.09,.38);x,z=d*cos(a),d*sin(a)
                y=.33+.49*j/16-.16*d
                oval(r.choice(['shrub','hedge','leaf']),x,z,y,.456,.408,.51,6,3)
                if k:
                    for i in range(5):
                        oval(r.choice(['rose','white','pink']),x+r.uniform(-.14,.14),z+r.uniform(-.16,.16),y+.24,.063,.07,.068,4,2)
        else:
            for j in range(50):
                a=j*2.399
                h=r.uniform(.26,.93)
                x,z=cos(a),sin(a);d=r.uniform(.14,.54)
                m=r.choice(['shrub','marsh','leaf'])
                def pt(t,u):
                    return x*d*(.31+.69*t)-z*u,z*d*(.31+.69*t)+x*u,h*(t+.16*sin(pi*t))
                face(m,[pt(.0,-.027),pt(.56,-.022),pt(.56,.022),pt(.0,.027)])
                face(m,[pt(.56,-.022),pt(1,0),pt(.56,.022)])
                if k==2 and j%7==0:segment('wood',pt(.72,0),pt(1.21,0),.012,4,.022)
        variants.append(mesh_from('Underplanting '+str(k),parts.pop(name)))
    for i,(x,z,h,w,k,y) in enumerate(site['cover']):
        ob=bpy.data.objects.new(f'Beds.{i:04}',variants[k])
        ob.scale=(w,w,h)
        ob.location=(x,-z,y);ob.rotation_euler.z=(i*2.399)%tau
        c.objects.link(ob)

def aim(ob,xyz,target):
    def b(p):return Vector((p[0],-p[2],p[1]))
    ob.location=b(xyz);ob.rotation_euler=(b(target)-b(xyz)).to_track_quat('-Z','Y').to_euler()
def lighting(scene):
    world=bpy.data.worlds.new('Daylight · 赣州');scene.world=world
    world.use_nodes=True
    tree=world.node_tree
    bg=tree.nodes.get('Background')
    sky=tree.nodes.new('ShaderNodeTexEnvironment')
    pixels=daylight()
    env=bpy.data.images.new('Sanjiang • Procedural sky',2048,1024,float_buffer=True)
    env.colorspace_settings.name='Linear Rec.709'
    env.pixels.foreach_set(pixels.ravel())
    env.pack()
    sky.image=env
    sky.location=(-320,260)
    tree.links.new(sky.outputs[0],bg.inputs['Color']);bg.inputs['Strength'].default_value=.91
    light=bpy.data.lights.new('Sun','SUN');light.energy=3.65
    light.angle=.027;light.color=(1,.902,.75)
    sun=bpy.data.objects.new('Sun · 西南',light)
    collection('12 Lighting').objects.link(sun);aim(sun,(-347,490,303),(0,0,0))
    scene.render.engine='CYCLES';scene.cycles.samples=32
    scene.cycles.max_bounces=4;scene.cycles.diffuse_bounces=2
    scene.cycles.use_denoising=True
    scene.view_settings.view_transform='AgX'
    scene.view_settings.look='AgX - High Contrast'
    scene.view_settings.exposure=.13
    scene.render.resolution_x=1600;scene.render.resolution_y=900;scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'
    scene.render.fps=25
    world.mist_settings.start=190
    world.mist_settings.depth=2400
    for cam in cameras:
        cd=bpy.data.cameras.new(cam['id']);cd.sensor_fit='VERTICAL';cd.sensor_height=24
        cd.lens=12/math.tan(math.radians(cam['fov'])/2)
        cd.clip_end=5000;cd.clip_start=.09
        ob=bpy.data.objects.new(cam['id'],cd);collection('13 Cameras').objects.link(ob)
        aim(ob,cam['p'],cam['target'])
        ob['source']=cam.get('source','design');ob['label']=cam['label']
    scene.camera=bpy.data.objects['entrance']
    scene['site_origin']='Library. +X along campus east, +Y along campus north, Z up. 28.73 deg rotation.'
    scene['attribution']='© OpenStreetMap contributors (ODbL), see SOURCES.md'
    scene.render.filepath='//../validation/preview.png'
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='VIEW_3D':
                sp=area.spaces.active
                sp.clip_end=5000;sp.clip_start=.09;sp.overlay.show_overlays=False
                sp.region_3d.view_distance=840
                sp.region_3d.view_perspective='CAMERA'
                sp.shading.color_type='MATERIAL';sp.shading.show_cavity=True
def make():
    if not bpy.app.background:raise RuntimeError('Use Blender in background mode only')
    bpy.ops.wm.read_factory_settings(use_empty=True)
    generate()
    objects=[]
    for full,g in parts.items():
        category,name=full.split('/',1)
        mesh=mesh_from(name,g)
        ob=bpy.data.objects.new(name,mesh)
        collection(category).objects.link(ob)
        objects.append(ob)
    bpy.context.view_layer.update()
    export_glb(objects)
    bake()
    if opts.web_only:return
    put_trees()
    put_beds()
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    bpy.context.preferences.filepaths.save_version=0
    lighting(scene)
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(project),compress=True)
    print('Saved editable scene:',project.name,flush=True)

if opts.reopen:bpy.ops.wm.open_mainfile(filepath=str(project))
else:make()
if opts.renders:
    opts.out.mkdir(exist_ok=True,parents=True)
    scene=bpy.context.scene
    scene.render.threads_mode="FIXED";scene.render.threads=6
    scene.cycles.samples=opts.samples
    scene.cycles.max_bounces=3
    for cam in cameras:
        if cam['id'] not in opts.renders and 'all' not in opts.renders:continue
        scene.camera=bpy.data.objects[cam['id']]
        scene.render.resolution_x=opts.width
        scene.render.resolution_y=round(opts.width*cam['ratio'][1]/cam['ratio'][0])
        scene.render.filepath=str(opts.out.resolve()/(cam['id']+'.png'))
        print('Rendering',cam['id'],flush=True)
        bpy.ops.render.render(write_still=True)
