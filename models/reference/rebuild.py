"""Reconstruct an editable campus from the PUBLIC mesh and vegetation streams.

Standalone Python 3.13, bpy 5.3.1 and NumPy. No V08 source package or network
access needed. Run scripts/export-ride.mjs first to include the optional ride.
All inputs are read only. The output is a separate, self-contained .blend.
"""
from __future__ import annotations
from math import atan, cos, pi, radians, sin, tan
import bpy
import finishes
import precipitation
from mathutils import Matrix, Quaternion, Vector
from seasons import attach_weather,still,weather_keys
from pathlib import Path
from collections import defaultdict
import argparse
import gzip
import json
import struct
import time
import numpy as np

ROOT=Path(__file__).resolve().parents[2]
ASSET=ROOT/'assets'
B=np.array([[1,0,0],[0,0,-1],[0,1,0]],dtype='f4')
B4=np.eye(4)
B4[:3,:3]=B
ROT=Quaternion((1,0,0),pi/2)
Z=Vector((0,0,1))

class Reader:
    def __init__(self,path,magic):
        self.data=gzip.decompress(path.read_bytes())
        assert self.data[:4]==magic
        self.at=4

    def fmt(self,fmt):
        layout=struct.Struct('<'+fmt)
        values=layout.unpack_from(self.data,self.at)
        self.at+=layout.size
        return values

    def header(self):
        n=self.fmt('I')[0]
        self.at+=n
        return json.loads(self.data[self.at-n:self.at])

    def array(self,t,n):
        a=np.frombuffer(self.data,dtype=t,count=n,offset=self.at)
        self.at+=a.nbytes
        return a

    def delta(self,n):
        a=self.array('u1',4*n).reshape(4,n).T.copy().view('<u4').ravel()
        return np.cumsum((a>>1).astype('i4')^-(a&1).astype('i4'),dtype='i4')

    def done(self):
        if self.at!=len(self.data):
            raise ValueError(f'Unexpected data at offset {self.at} of {len(self.data)}')

def obj(name,data,coll):
    o=bpy.data.objects.new(name,data)
    coll.objects.link(o)
    return o

def collection(parent,name):
    c=bpy.data.collections.new(name)
    parent.children.link(c)
    return c

def mesh(name,v,f,mats,labels=None,uv=None,colors=None):
    """Bulk load triangles. Keep shared mesh data and split material boundaries."""
    m=bpy.data.meshes.new(name)
    v=np.ascontiguousarray(v,dtype='f4').reshape(-1,3)
    f=np.ascontiguousarray(f,dtype='i4').reshape(-1,3)
    m.vertices.add(len(v))
    m.vertices.foreach_set('co',v.ravel())
    m.loops.add(f.size)
    m.loops.foreach_set('vertex_index',f.ravel())
    m.polygons.add(len(f))
    m.polygons.foreach_set('loop_start',np.arange(0,f.size,3,dtype='i4'))
    for mat in mats:m.materials.append(mat)
    if labels is not None:
        m.polygons.foreach_set('material_index',np.ascontiguousarray(labels,dtype='i4').ravel())
    m.update(calc_edges=True)
    # New meshes default to interpolated vertex normals in bpy 5.3. A lake
    # sharing perimeter vertices with the bank must retain a level normal.
    if colors is None:m.polygons.foreach_set('use_smooth',np.zeros(len(f),dtype='?'))
    if uv is not None:
        layer=m.uv_layers.new(name='Projection')
        layer.data.foreach_set('uv',np.ascontiguousarray(uv[f.ravel()],dtype='f4').ravel())
    if colors is not None:
        buf=np.ones((len(v),4),dtype='f4')
        buf[:,:3]=colors
        layer=m.color_attributes.new(name='Tint',type='FLOAT_COLOR',domain='POINT')
        layer.data.foreach_set('color',buf.ravel())
    return m

def packed(name):
    prior=next((im for im in bpy.data.images if im.filepath=='//Textures/'+name),None)
    if prior:return prior
    image=bpy.data.images.load(str(ASSET/name))
    image.pack()
    image.filepath='//Textures/'+name
    for part in image.packed_files:part.filepath=image.filepath
    return image

def node(tree,kind,x,y):
    n=tree.nodes.new('ShaderNode'+kind)
    n.location=(x,y)
    return n

def material(name,rgb,rough=.63,metal=0.,emit=0.,image=None,alpha=False,tint=False,noise=0,amp=.01):
    mat=bpy.data.materials.new(name)
    mat.diffuse_color=(*rgb,1)
    if not mat.node_tree:mat.use_nodes=True
    tree=mat.node_tree
    bs=tree.nodes.get('Principled BSDF')
    bs.location=(160,220)
    tree.nodes.get('Material Output').location=(510,220)
    bs.inputs['Base Color'].default_value=(*rgb,1)
    bs.inputs['Roughness'].default_value=rough
    bs.inputs['Metallic'].default_value=metal
    if emit:
        bs.inputs['Emission Color'].default_value=(*rgb,1)
        bs.inputs['Emission Strength'].default_value=emit
    if image:
        tex=node(tree,'TexImage',-560,260)
        tex.image=image
        tex.extension='EXTEND'
        tree.links.new(tex.outputs['Color'],bs.inputs['Base Color'])
        if alpha:
            tree.links.new(tex.outputs['Alpha'],bs.inputs['Alpha'])
            mat.surface_render_method='DITHERED'
    if tint:
        c=node(tree,'Attribute',-550,300);c.attribute_name='Tint'
        tree.links.new(c.outputs['Color'],bs.inputs['Base Color'])
    if noise:
        xyz=node(tree,'NewGeometry',-900,-190)
        n=node(tree,'TexNoise',-590,-170)
        n.inputs['Scale'].default_value=noise
        n.inputs['Detail'].default_value=3.1
        tree.links.new(xyz.outputs['Position'],n.inputs['Vector'])
        bump=node(tree,'Bump',-150,-175)
        bump.inputs['Strength'].default_value=.38
        bump.inputs['Distance'].default_value=amp
        tree.links.new(n.outputs['Fac'],bump.inputs['Height'])
        tree.links.new(bump.outputs[0],bs.inputs['Normal'])
    return mat

def tiling(mat,img,slot,scale,vertical):
    # Apply one (border-inset) atlas cell, with repeating metric UVs that
    # remain aligned when buildings are moved using the original pivot.
    tree=mat.node_tree
    bs=tree.nodes.get('Principled BSDF')
    geo=node(tree,'NewGeometry',-1750,790)
    def vec(mode,x,y,src,operand=None):
        n=node(tree,'VectorMath',x,y);n.operation=mode
        tree.links.new(src,n.inputs[0])
        if operand is not None:n.inputs[1].default_value=operand
        return n
    pos=geo.outputs['Position']
    if vertical:
        # Wrap two orthogonal facades by combining the horizontal components.
        parts=node(tree,'SeparateXYZ',-1540,850)
        tree.links.new(pos,parts.inputs[0])
        add=node(tree,'Math',-1340,880);add.operation='ADD'
        for i in range(2):tree.links.new(parts.outputs[i],add.inputs[i])
        xy=node(tree,'CombineXYZ',-1140,840)
        tree.links.new(add.outputs[0],xy.inputs[0]);tree.links.new(parts.outputs[2],xy.inputs[1])
        pos=xy.outputs[0]
    n=vec('MULTIPLY',-910,840,pos,(scale,scale,scale))
    n=vec('FRACTION',-720,840,n.outputs[0])
    n=vec('MULTIPLY',-530,840,n.outputs[0],(.496,.496,0))
    n=vec('ADD',-340,840,n.outputs[0],(.002+.5*(slot%2),.502-.5*(slot//2),0))
    tex=node(tree,'TexImage',-145,850);tex.image=img
    tree.links.new(n.outputs[0],tex.inputs['Vector'])
    rgb=mat.diffuse_color[:3]
    mix=node(tree,'MixRGB',-143,503);mix.blend_type='MIX'
    mix.inputs[0].default_value=.31 if vertical else .219 if slot==0 else .56
    mix.inputs[1].default_value=(*rgb,1)
    tree.links.new(tex.outputs[0],mix.inputs[2])
    tree.links.new(mix.outputs[0],bs.inputs['Base Color'])

def palette(meta):
    result=[]
    stone=packed('inscription.webp')
    atlas=packed('materials.webp')
    for name,k,c in meta['palette']:
        rough,metal,emit,noise,amp=.64,0.,0.,0.,.01
        if k==8:
            rough,metal=.139,.53
            if '玻璃门拉手' not in name:
                c=(.007+.89*c[0],.013+.65*c[1],.021+.615*c[2])
        if k==9:emit=.34
        if k==11:rough,metal,noise,amp=.077,.692,2.71,.0224
        if k==12:noise,amp=4.6,.064
        if k==13:rough,metal=.36,.1
        if k==14:rough,metal=.31,.61
        if k in (17,18):emit=.045
        if k==22:rough,metal=.29,.47;c=(.377,.273,.208)
        if k==1:c=(.108,.206,.017)
        if k in (1,4,5,6,7,19):noise,amp=4.1,.014
        lettering='馆名' in name or '馆字' in name
        if lettering:emit=.15
        if k==11:c=[.143,.217,.209]
        mat=material(name,c,rough,metal,emit,stone if k==12 else None,noise=noise,amp=amp)
        if k in (1,5,6,19):
            slot,scale={1:(0,.147),5:(1,.201),6:(3,.138),19:(2,.201)}[k]
            tiling(mat,atlas,slot,scale,k==19)
        if k==1:finishes.sod(mat)
        if k in (5,19):finishes.masonry(mat,k==19)
        if k==8:finishes.glass(mat,name)
        if name.startswith(('57 | 岸石','49 | 林下土壤','97 | 淡色水刷石','97 | 灰白花岗岩')):finishes.mineral(mat)
        light=3.4 if lettering else {9:8.6,17:2.56,18:2.3,13:.29}.get(k,0.)
        if k not in (11,15):
            attach_weather(mat,ground=k==1,plant=k==2,snow=k not in (8,9,17,18),
                           wet=k in (5,6,10,19,20),light=light,
                           evening=(.045,.112,.131) if k==22 else None,emission=(1.,.835,.62) if k==9 else None)
        result.append(mat)
    return result


class Scatter:
    """One editable point per plant, with per-point scale and rotation.

    Source objects remain as native mesh templates. A small number of geometry
    nodes modifiers replaces tens of thousands of individual object IDs.
    """
    def __init__(self,parent):
        self.samples=collection(parent,'90 模板库 · 树木与地被')
        self.samples.hide_render=True
        self.samples.hide_viewport=True

    def add(self,coll,name,source,points,scales,angles,as_bounds=False):
        if not len(points):return
        template=obj('样株 · '+name,source,self.samples)
        m=bpy.data.meshes.new('点位 · '+name)
        m.vertices.add(len(points))
        m.vertices.foreach_set('co',np.array(points,dtype='f4').ravel())
        for key,array in (('plant_scale',scales),('plant_rotation',angles)):
            attr=m.attributes.new(key,'FLOAT_VECTOR','POINT')
            attr.data.foreach_set('vector',np.array(array,dtype='f4').ravel())
        m.update()
        field=obj(name,m,coll)
        field['点位数量']=len(points)
        if as_bounds:field.display_type='BOUNDS'
        mod=field.modifiers.new('按点位复用几何','NODES')
        group=bpy.data.node_groups.new('分布 · '+name,'GeometryNodeTree')
        mod.node_group=group
        group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        def create(k,x,y):
            n=group.nodes.new(k);n.location=(x,y);return n
        start=create('NodeGroupInput',-360,190)
        ref=create('GeometryNodeObjectInfo',-390,0)
        ref.inputs['Object'].default_value=template
        ref.transform_space='ORIGINAL'
        ref.inputs['As Instance'].default_value=True
        emit=create('GeometryNodeInstanceOnPoints',110,190)
        end=create('NodeGroupOutput',400,190)
        group.links.new(start.outputs[0],emit.inputs['Points'])
        group.links.new(ref.outputs['Geometry'],emit.inputs['Instance'])
        for j,key in enumerate(('Scale','Rotation')):
            read=create('GeometryNodeInputNamedAttribute',-120,-160-195*j)
            read.data_type='FLOAT_VECTOR'
            read.inputs['Name'].default_value='plant_'+key.lower()
            group.links.new(read.outputs['Attribute'],emit.inputs[key])
        group.links.new(emit.outputs['Instances'],end.inputs[0])
        return field

def district(name,role,pos):
    if any(s in name for s in ('图书馆','圖書館','阅览室','西侧书廊')):return '01 图书馆与环岛'
    if any(s in name for s in ('校名石','旗帜','南阳门','旗台','地标原石')):return '02 南阳门与旗台'
    if any(s in name for s in ('冶金','文化长廊','回纹','印纹','校训','广场','女神')):return '03 广场与公共艺术'
    if any(s in name for s in ('泳池','操场','排球','篮球','球场','体育','网球','田径','运动','栏网')):return '04 体育区'
    if any(s in name for s in ('宿舍','公寓','生活区','食堂','悯农','思源')):return '05 宿舍与食堂'
    if role=='water' or any(s in name for s in ('临水','滨水','湖','岸','水系','石桥','桥洞','拱桥')):return '06 水岸与桥'
    if role in ('city','skyline') or name.startswith(('远景','校外','远山','背景')):return '09 校外示意'
    if role in ('street','near') or any(s in name for s in ('路灯','车筐','路缘','座椅','垃圾','单车','停车','树池','导视')):return '08 街具与细部'
    if any(s in name for s in ('路面','车行','沥青','园路','地块','地形','车道','大地','铺装','路网','人行','草地','道路')):return '07 地面与道路'
    return '10 教学与其他建筑'

def architecture(sc,scatter,spec):
    colors=palette(spec)
    lettering=material('图书馆 · 背发光字',(.862,.82,.731),.35,.28,.174)
    attach_weather(lettering,snow=False,light=2.14,emission=(1.,.887,.773))
    reader=Reader(ASSET/'atelier.bin',b'JXA1')
    reader.header()
    groups={}
    def group(name):
        if name not in groups:groups[name]=collection(sc.collection,name)
        return groups[name]
    nobjects=0
    for j,(name,role,n,nf,count,*_) in enumerate(spec['meshes']):
        p=np.column_stack([reader.delta(n) for _ in range(3)]).astype('f4')*.001
        ids=reader.array('u1',n)
        f=reader.delta(nf*3).reshape(-1,3)
        poses=reader.array('<f4',count*12).reshape(-1,3,4)
        slots,indices=np.unique(ids[f[:,0]],return_inverse=True)
        mats=[lettering if name.startswith('圖書館 |') else colors[k] for k in slots]
        # Bases are distinct from the inscription, whose UVs recover the
        # original projection on the face of the stone.
        uv=None
        if any(spec['palette'][k][1]==12 for k in slots):
            uv=np.column_stack([p[:,0]*.0411798506+.52173913,p[:,1]*.239137194-.116196764])
        coords=p@B.T
        center=(coords.max(axis=0)+coords.min(axis=0))*.5
        if count:center=np.zeros(3,'f4')
        g=mesh(name,coords-center,f,mats,indices,uv)
        if name.startswith('湖岸 • 不规则石带'):
            g.polygons.foreach_set('use_smooth',np.ones(len(f),dtype='?'))
        if name.startswith('草地 | 自然杂草') and count>32:
            loc=[];scale=[];angle=[]
            for pose in poses:
                mat=np.eye(4);mat[:3,:4]=pose
                t,q,s=Matrix(B4@mat@B4.T).decompose()
                loc.append(tuple(t));scale.append(tuple(s));angle.append(tuple(q.to_euler('XYZ')))
            scatter.add(group('14 自然草地'),name,g,loc,scale,angle,as_bounds=True)
            continue
        coll=group(district(name,role,center))
        if not count:
            part=obj(name,g,coll)
            part.location=center.tolist()
            nobjects+=1
        else:
            for pose in poses:
                mat=np.eye(4);mat[:3,:4]=pose
                part=obj(name,g,coll)
                part.matrix_world=Matrix(B4@mat@B4.T)
                nobjects+=1
        if j%100==0:print('Architecture',j,'/',len(spec['meshes']),flush=True)
    reader.done()
    print('Editable structures',nobjects,flush=True)

def crowns(index,fraction,mat):
    # Two perpendicular, alpha-masked Cycles elevations for background trees.
    p=[];uv=[];f=[]
    for i in range(2):
        frame=2*index+i;dx=frame%4;dy=3-frame//4
        for s,t in ((0,0),(1,0),(1,1),(0,1)):
            w=(s-.5)/fraction
            p.append([0 if i else w,w if i else 0,.5+(t-.5)/fraction])
            uv.append([(.994*s+.003+dx)/4,(.994*t+.003+dy)/4])
        j=4*i;f.extend([[j,j+1,j+2],[j,j+2,j+3]])
    return mesh('远景冠幅 %02d'%index,p,np.asarray(f),[mat],uv=np.asarray(uv))

def sprouts(p,f,rgb,tips,index):
    # Leaf planes are cut into pointed three-dimensional sprays around the
    # same original branch tips as the near tree LOD in the browser.
    n=len(tips)
    if n==0:return p,f,rgb
    rng=np.random.default_rng(3608+index)
    base=np.arctan2(tips[:,2],tips[:,0])+rng.uniform(-1.38,1.38,n)
    elev=(-.57 if index==4 else .38)+rng.uniform(-.8,.8,n)
    width=[.021,.021,.024,.022,.022,.019,.028,.029][index]
    r=width*rng.uniform(.74,1.49,(n,1))
    a=np.column_stack([-np.sin(base),rng.uniform(-.29,.29,n),np.cos(base)])*r
    b=np.column_stack([np.cos(base)*np.cos(elev),np.sin(elev),np.sin(base)*np.cos(elev)])*r
    tone=rng.uniform(.54,1.26,(n,1))*(.67+.43*tips[:,1,None])
    v=[p];tri=[f];co=[rgb]
    for j in (-1,0,1):
        d=b+.92*j*a
        s=.338*(a-.57*j*b)
        end=tips+(.83 if j else 1.46)*d
        mid=tips-.08*d
        mid[:,1]+=.22*r[:,0]
        start=tips-d
        v.extend([start,mid-s,end,mid+s])
        i=np.arange(n)+len(p)+(j+1)*4*n
        tri.extend([np.column_stack([i,i+n,i+2*n]),np.column_stack([i,i+2*n,i+3*n])])
        leaf=np.array([[.055,.169,.018],[.098,.222,.027],[.055,.124,.019]])[j+1]
        co.extend([leaf*tone*t for t in (.58,.81,1.1,.88)])
    return np.vstack(v),np.vstack(tri),np.vstack(co)

def vegetation(sc,spec,scatter,all_mesh):
    data=Reader(ASSET/'nursery.bin',b'JXT1')
    name=['偏冠乔木 A','偏冠乔木 B','香樟','朴树','垂枝','窄冠乔木','沿街乔木','外围樟树','蒲葵 A','蒲葵 B','蒲葵 C','蒲葵 D']
    branches=material('植物 · 枝干和叶色',(.08,.178,.034),tint=True)
    far=material('植物 · 远景树冠',(.11,.185,.046),image=packed('canopy.webp'),alpha=True)
    attach_weather(branches,plant=True)
    finishes.thin_leaves(branches)
    attach_weather(far,plant=True)
    nearGroup=collection(sc.collection,'11 行道树与蒲葵')
    farGroup=collection(sc.collection,'12 林带与远景树')
    active=0
    def coords(n):return data.array('<i2',3*n).reshape(3,n).T.astype('f4')/24000.
    for index in range(12):
        fraction,n,nf,nt=data.fmt('fIII')
        v=coords(n)
        rgb=data.array('u1',3*n).reshape(-1,3).astype('f4')/255.
        data.array('u1',n)
        tri=data.array('<u2',3*nf).reshape(-1,3)
        tips=coords(nt)
        v,tri,rgb=sprouts(v,tri,rgb,tips,index)
        hi=mesh(name[index],v@B.T,tri,[branches],colors=rgb)
        lo=crowns(index,fraction,far) if index<8 else None
        for close in [True,False]:
            points=[];scales=[];angles=[]
            for x,z,h,kind,seed,w,base,code in spec['trees']:
                if code!=index:continue
                # Keep full 3D fronds and 3D trees by camera paths and the core.
                detail=all_mesh or index>=8 or max(abs(x),abs(z))<176 or (abs(x)<83 and 0<z<452)
                if close!=detail:continue
                points.append((x,-z,base))
                scales.append((h,h,h))
                angles.append((0.,0.,(seed%628)*.01))
            active+=len(points)
            if points:
                scatter.add(nearGroup if close else farGroup,name[index]+(' · 近景' if close else ' · 远景'),
                            hi if close else lo,points,scales,angles)
    data.done()
    print('Planting',active,'trees',flush=True)

def groundcover(sc,spec,scatter):
    group=collection(sc.collection,'13 地被与花境')
    leaf=material('草叶 · 色差',(.104,.179,.023),tint=True)
    attach_weather(leaf,ground=True)
    finishes.thin_leaves(leaf,.31)
    finishes.turf(scatter,group,leaf,mesh)
    rng=np.random.default_rng(120)
    for k,name in enumerate(['灌木丛','绿篱','岸草','草墩','花境']):
        pts=[];scales=[];rot=[]
        for x,z,h,d,j,base in spec['cover']:
            if j!=k:continue
            pts.append((x,-z,base));scales.append((d,d,h));rot.append((0,0,float(rng.uniform(0,2*pi))))
        v,f,tint=finishes.planting_bed(k,rng)
        g=mesh(name,v,f,[leaf],colors=tint)
        scatter.add(group,name,g,pts,scales,rot,as_bounds=k==3)
    print('Understorey',len(spec['cover']),flush=True)


def camera(coll,name,lens,position,rotation):
    data=bpy.data.cameras.new(name)
    data.type='PERSP';data.sensor_fit='HORIZONTAL';data.sensor_width=36
    data.clip_end=6000;data.clip_start=.055;data.lens=lens
    data.display_size=1.9
    cam=obj(name,data,coll)
    cam.rotation_mode='QUATERNION';cam.rotation_quaternion=rotation
    cam.location=position
    return cam

def frame_setup(sc,world,fps,shared):
    sc.unit_settings.system='METRIC';sc.unit_settings.scale_length=1.
    sc.render.engine='CYCLES'
    sc.render.resolution_x=1920;sc.render.resolution_y=1080
    sc.render.resolution_percentage=100
    sc.world=world
    sc.render.fps=fps;sc.render.fps_base=1
    sc.cycles.samples=40
    sc.cycles.max_bounces=5;sc.cycles.diffuse_bounces=2
    sc.cycles.transparent_max_bounces=12
    sc.cycles.use_denoising=True;sc.cycles.use_adaptive_sampling=True
    sc.render.image_settings.file_format='PNG';sc.render.image_settings.color_mode='RGB'
    sc.render.filepath='//renders/'+sc.name+'/frame_'
    sc.view_settings.view_transform='AgX'
    sc.view_settings.look='AgX - Medium High Contrast'
    for group in shared:sc.collection.children.link(group)

def environment(sc,dusk):
    world=bpy.data.worlds.new('东园 · 暮色' if dusk else '东园 · 日光')
    if not world.node_tree:world.use_nodes=True
    t=world.node_tree
    sky=t.nodes.get('Background')
    sky.inputs['Strength'].default_value=.8 if dusk else .661
    coord=node(t,'TexCoord',-1180,400)
    sep=node(t,'SeparateXYZ',-970,440)
    t.links.new(coord.outputs['Generated'],sep.inputs[0])
    mul=node(t,'Math',-770,445)
    mul.operation='MULTIPLY_ADD';mul.inputs[1].default_value=1.2;mul.inputs[2].default_value=.16
    t.links.new(sep.outputs[2],mul.inputs[0])
    ramp=node(t,'ValToRGB',-518,421)
    colors=[(0,(.11,.12,.16)),(.18,(1.31,1.19,1.136)),(.47,(.802,.974,1.12)),(1.,(.152,.254,.425))] if dusk else [
        (0,(.51,.556,.591)),(.18,(1.46,1.68,1.91)),(.53,(.183,.537,1.535)),(1.,(.074,.312,1.218))]
    ramp.color_ramp.interpolation='EASE'
    elements=ramp.color_ramp.elements
    elements.remove(elements[1])
    for i,(h,c) in enumerate(colors):
        e=elements.new(h) if i else elements[0]
        e.position=h;e.color=(*c,1.)
    t.links.new(mul.outputs[0],ramp.inputs[0])
    # Use the same ray-marched volume bake as the browser. Red is opacity
    # and green stores occlusion-weighted sky light, both in linear space.
    def operation(key,a,b=None,x=-980,y=-370):
        n=node(t,'Math',x,y);n.operation=key
        for i,val in enumerate((a,b)):
            if val is None:continue
            if isinstance(val,(float,int)):n.inputs[i].default_value=val
            else:t.links.new(val,n.inputs[i])
        return n.outputs[0]
    if not dusk:
        so=node(t,'SeparateXYZ',-2230,-352)
        t.links.new(coord.outputs['Generated'],so.inputs[0])
        phi=operation('ARCTAN2',so.outputs[0],so.outputs[1],-2030,-350)
        u=operation('MULTIPLY',phi,1/pi,-1830,-350)
        u=operation('ADD',u,.814,-1630,-350)
        el=operation('ARCSINE',so.outputs[2],None,-2030,-596)
        vv=operation('MULTIPLY',el,1.455,-1830,-615)
        vv=operation('MINIMUM',vv,.9995,-1630,-610)
        vv=operation('MAXIMUM',vv,.001,-1430,-610)
        co=node(t,'CombineXYZ',-1210,-407)
        t.links.new(u,co.inputs[0]);t.links.new(vv,co.inputs[1])
        tex=node(t,'TexImage',-1010,-437)
        tex.image=packed('cumulus.webp');tex.image.colorspace_settings.name='Non-Color'
        t.links.new(co.outputs[0],tex.inputs[0])
        rgb=node(t,'SeparateColor',-713,-430)
        t.links.new(tex.outputs['Color'],rgb.inputs[0])
        bottom=operation('MAXIMUM',rgb.outputs[0],.051,-520,-700)
        light=operation('DIVIDE',rgb.outputs[1],bottom,-277,-570)
        height=operation('MULTIPLY',vv,8.7,-520,-930)
        weight=operation('MINIMUM',height,1.,-276,-930)
        fac=operation('MULTIPLY',rgb.outputs[0],weight,-74,-841)
        cloud=node(t,'MixRGB',-63,-416)
        cloud.inputs[1].default_value=(.48,.60,.84,1.)
        cloud.inputs[2].default_value=(2.92,2.93,3.04,1.)
        t.links.new(light,cloud.inputs[0])
        mix=node(t,'MixRGB',196,28)
        t.links.new(fac,mix.inputs[0]);t.links.new(ramp.outputs[0],mix.inputs[1])
        t.links.new(cloud.outputs[0],mix.inputs[2])
        bg=mix.outputs[0]
    else:
        # Warm near-horizon disc and atmosphere in the same direction as the sun.
        dot=node(t,'VectorMath',-788,-130);dot.operation='DOT_PRODUCT'
        t.links.new(coord.outputs['Generated'],dot.inputs[0])
        dot.inputs[1].default_value=Vector((-.8791,.46616,.09905)).normalized()
        dotp=operation('MAXIMUM',dot.outputs['Value'],0.,-551,-144)
        bloom=operation('POWER',dotp,116.,-340,-138)
        disc=operation('POWER',dotp,3160.,-345,-364)
        annulus=operation('MULTIPLY',disc,8.,-130,-367)
        combined=operation('ADD',bloom,annulus,40,-299)
        mix=node(t,'MixRGB',257,210);mix.blend_type='ADD'
        mix.inputs[0].default_value=1.
        t.links.new(ramp.outputs[0],mix.inputs[1])
        mulcolor=node(t,'VectorMath',80,-39);mulcolor.operation='SCALE'
        mulcolor.inputs[0].default_value=(3.163,1.786,.827)
        t.links.new(combined,mulcolor.inputs['Scale'])
        t.links.new(mulcolor.outputs[0],mix.inputs[2])
        bg=mix.outputs[0]
    # Distant aerosol layers and lit high clouds vary with each shot.
    # Only the visible sky and mirror rays use the display tones. Softly
    # boost indirect light down in the arcades and under dense foliage.
    bg=finishes.skylight(t,bg,coord.outputs['Generated'],sep.outputs[2],dusk)
    sky.location=(2038,180)
    t.nodes.get('World Output').location=(2318,180)
    t.links.new(bg,sky.inputs[0])
    group=collection(sc.collection,'15 环境光')
    sun=bpy.data.lights.new('暮光' if dusk else '日光',type='SUN')
    sun.energy=1.68 if dusk else 3.63
    sun.color=(1.,.542,.26) if dusk else (1.,.907,.767)
    sun.angle=radians(2.15 if dusk else 1.26)
    o=obj('太阳',sun,group)
    source=Vector((-.8791,.46616,.09905)) if dusk else Vector((.49,-.62,.87))
    o.location=source*320
    o.rotation_euler=(-source).to_track_quat('-Z','Y').to_euler()
    return world

def fixed_cameras(sc,meta):
    group=collection(sc.collection,'16 固定机位 · 16∶9')
    for key,label,p,q,fov in meta['cameras']:
        lens=.5625*18/tan(radians(fov)*.5)
        eye=(p[0],-p[2],p[1])
        ori=ROT@Quaternion((q[3],*q[:3])).normalized()
        o=camera(group,key+' | '+label,lens,eye,ori)
        o['机位']=key
        if key=='A01':sc.camera=o
    print('Static cameras',len(meta['cameras']),flush=True)

def animate(block,name,first,path,keys):
    source=block.animation_data_create()
    if source.action is None:source.action=bpy.data.actions.new(name)
    a=source.action
    t=np.arange(first,first+len(keys),dtype='f4')
    for index,vals in enumerate(np.asarray(keys,dtype='f4').T):
        fc=a.fcurve_ensure_for_datablock(block,path,index=index)
        kf=fc.keyframe_points;kf.add(len(t))
        kf.foreach_set('co',np.column_stack((t,vals)).ravel())
        for k in kf:k.interpolation='LINEAR'
        fc.update()

def motion(o,first,xyz,rotations):
    quat=np.array(rotations,'f4')
    # Avoid an antipodal quaternion jump when the yaw wraps around north.
    for i in range(1,len(quat)):
        if np.dot(quat[i-1],quat[i])<0:quat[i]*=-1
    o.rotation_mode='QUATERNION'
    animate(o,'轨迹 · '+o.name,first,'location',xyz)
    animate(o,'轨迹 · '+o.name,first,'rotation_quaternion',quat)

def flight(meta,shared):
    sc=bpy.data.scenes.new('02 东园航拍 · 十二镜')
    frame_setup(sc,environment(sc,False),meta['fps'],shared)
    sc.frame_end=len(meta['trajectory'])
    group=collection(sc.collection,'17 航线相机 · 30fps')
    for i,(title,lens,season,start,n) in enumerate(meta['shots']):
        p=[];q=[]
        for x,y,z,yaw,pitch,roll in meta['trajectory'][start:start+n]:
            r=radians(yaw);e=radians(pitch)
            axis=Vector((sin(r)*cos(e),cos(r)*cos(e),sin(e)))
            ori=Quaternion(axis,-radians(roll))@axis.to_track_quat('-Z','Y')
            p.append((x,y,z));q.append(tuple(ori))
        name=f'F{i+1:02d} | {title}'
        cam=camera(group,name,lens,p[0],q[0])
        cam['季节']='春夏秋冬'[season]
        motion(cam,start+1,p,q)
        marker=sc.timeline_markers.new(name,frame=start+1)
        marker.camera=cam
        if i==0:sc.camera=cam
    weather_keys(sc,'flight')
    precipitation.elements(sc,'flight',np.array(meta['trajectory'])[:,:3],collection,obj,animate,material,mesh)
    sc.frame_set(1)

def rail_scene(path,shared):
    r=Reader(path,b'JXR1');meta=r.header()
    sc=bpy.data.scenes.new('03 四季过山车 · 车头')
    frame_setup(sc,environment(sc,False),meta['fps'],shared)
    sc.frame_end=meta['n']
    rail=collection(sc.collection,'18 '+meta['title']+' · 虚构线路')
    for label,n,nf,count,rgb,tinted in meta['meshes']:
        v=r.array('<f4',3*n).reshape(-1,3)
        f=r.array('<u4',nf*3).reshape(-1,3)
        tint=r.array('<f4',n*3).reshape(-1,3) if tinted else None
        if count:
            mat=r.array('<f4',16*count).reshape(-1,4,4).transpose((0,2,1))
            v=((v[None,:,:]@mat[:,:3,:3].transpose((0,2,1)))+mat[:,None,:3,3]).reshape(-1,3)
            f=(f[None,:,:]+np.arange(count,dtype='u4')[:,None,None]*n).reshape(-1,3)
        m=material('过山车 · '+label,rgb,.35,.27,tint=tinted)
        # Car local axes stay in Three.js order. Their animated quaternions
        # explicitly map them into the Blender world basis.
        g=mesh(label,v if tinted else v@B.T,f,[m],colors=tint)
        if tinted:body=g
        else:obj(label,g,rail)
    frame=r.array('<f4',36*(meta['n']+1)).reshape(-1,36)
    r.done()
    cam=camera(rail,'车头 · 第一人称',16,(0,0,0),(1,0,0,0))
    for j in range(5):
        k=8+7*(j-1) if j else 0
        ob=obj('车厢 %d'%j,body,rail) if j else cam
        rotations=[tuple(ROT@Quaternion((a[3],*a[:3])).normalized()) for a in frame[:,k+3:k+7]]
        motion(ob,1,frame[:,k:k+3]@B.T,rotations)
    lens=.5625*18/np.tan(np.radians(frame[:,7])*.5)
    animate(cam.data,'车头 · 视场角',1,'lens',lens[:,None])
    sc.camera=cam
    weather_keys(sc,'ride')
    precipitation.elements(sc,'ride',frame[:,:3]@B.T,collection,obj,animate,material,mesh)
    sc.frame_set(1)
    print('Rail',len(frame)-1,'frames',flush=True)

def comparison_scenes(shared):
    # Same landmarks, aspect ratios and bank angles as the interactive comparison.
    overrides=json.loads((ROOT/'data/alignment.json').read_text())
    sites={p['id']:{**p,**overrides[p['id']]} for p in json.loads((ROOT/'data/places.json').read_text()) if p['id'] in overrides}
    for name,w,h,views in [('04 湖畔晚霞 · 实拍对位',2190,963,['sunset']),
                           ('05 草坪与广场 · 实拍对位',1920,1440,['lawn','plaza'])]:
        sc=bpy.data.scenes.new(name)
        dark=views[0]=='sunset'
        frame_setup(sc,environment(sc,dark),30,shared)
        sc.render.resolution_x=w;sc.render.resolution_y=h;sc.frame_end=len(views)
        group=collection(sc.collection,'19 照片构图 · 估计机位')
        for j,key in enumerate(views):
            view=sites[key]
            location=Vector(view['p']);forward=Vector(view['target'])-location
            forward=ROT@forward.normalized()
            ori=forward.to_track_quat('-Z','Y')@Quaternion(Z,view['roll'])
            lens=18./((w/h)*tan(radians(view['fov'])*.5))
            cam=camera(group,key+' | '+view['name'],lens,ROT@location,ori)
            cam['机位']=key
            if j==0:sc.camera=cam
            marker=sc.timeline_markers.new(cam.name,frame=j+1);marker.camera=cam
        if dark:
            still(sc,twilight=1.)
        else:weather_keys(sc,'proof')
        sc.frame_set(1)

def facade_lights(sc):
    # Static local luminaires shared by the waterside and optional dusk stills.
    # Areas project towards the red panels and skim the stone below the soffit.
    group=collection(sc.collection,'20 夜景 · 图书馆壁洗光')
    def area(p,t,w,h,power,rgb):
        src=bpy.data.lights.new('檐灯',type='AREA')
        src.energy=power;src.color=rgb;src.shape='RECTANGLE';src.size=w;src.size_y=h
        lamp=obj('图书馆 · 洗墙',src,group);lamp.location=p
        lamp.rotation_euler=(Vector(t)-Vector(p)).to_track_quat('-Z','Y').to_euler()
    ribbon=material('天际线 · 檐下灯带',(.978,.947,.82),.56,.08,4.43)
    # The narrow light sits just inside the metal shading fins. Use a
    # continuous strip to avoid sampling thousands of small point sources.
    for axis in (0,1):
        def at(u,d,h):return (u,-d,h) if not axis else (d,-u,h)
        length=51.7 if not axis else 50.7
        inset=51.21 if not axis else 52.29
        sides=[at(a*length,inset,b) for a,b in ((-1,31.53),(1,31.53),(1,31.709),(-1,31.709))]
        tri=np.array([[0,1,2],[0,2,3]],dtype='i4')
        g=mesh('灯带',np.array(sides),tri,[ribbon])
        obj('图书馆 · 幕墙灯带',g,group)
        # Row of lights below the red plaque.
        verts=[at(x,49.64,z) for x,z in ((-6.7,12.51),(6.7,12.51),(6.7,12.622),(-6.7,12.622))]
        obj('门楣光带',mesh('门楣',np.asarray(verts),tri,[ribbon]),group)
        points=[];faces=[]
        rng=np.random.default_rng(123+axis)
        # Sparse reading lights behind the upper fins.
        for h in (26.5,27.9,30.1,32.84,34.,35.54,37.15):
            for u in np.arange(-50.,50.,1.91):
                if rng.random()>.294:continue
                i=len(points)
                points.extend(at(u+a,inset+.025,h+b) for a,b in ((0,0),(.14,0),(.14,.074),(0,.074)))
                faces.extend(((i,i+1,i+2),(i,i+2,i+3)))
        obj('阅览层光点',mesh('灯点',np.asarray(points),np.asarray(faces),[ribbon]),group)
        for s in range(-2,3):
            area(at(s*7.5,51.3,23.37),at(s*7.5,48.,17.),2.45,.71,236.,(1.,.935,.861))
        for s in (-1,1):
            for x in (28.,44.):
                area(at(s*x,51.52,23.38),at(s*x,47.,13.),3.6,.51,561.,(.876,.945,1.))
        area(at(0,51.24,12.13),at(0,48.,6.),12.,.38,1450.,(1.,.876,.697))

def screen(camera):
    # Start the saved file looking through the lakeside camera, with clean
    # overlays. Solid colours make navigation practical without compiling nodes.
    for scn in bpy.data.screens:
        for area in scn.areas:
            if area.type!='VIEW_3D':continue
            space=area.spaces.active
            space.clip_start=.05;space.clip_end=6800
            space.region_3d.view_distance=285.
            space.region_3d.view_location=(0,0,8)
            space.region_3d.view_perspective='CAMERA'
            space.region_3d.view_camera_zoom=6.
            space.camera=camera
            space.shading.type='SOLID'
            space.shading.color_type='MATERIAL'
            space.shading.show_cavity=True
            space.shading.show_object_outline=False
            space.shading.cavity_type='SCREEN'
            space.overlay.show_overlays=False

def main():
    cli=argparse.ArgumentParser(description=__doc__)
    cli.add_argument('output',type=Path)
    cli.add_argument('--rail',type=Path)
    cli.add_argument('--dusk',action='store_true')
    cli.add_argument('--full-trees',action='store_true')
    args=cli.parse_args()
    output=args.output.resolve()
    if output.suffix!='.blend' or output.name in ('Day.blend','Dusk.blend','Sanjiang-East.blend'):
        raise ValueError('Provide a separate destination such as Sanjiang-East-HD.blend')
    output.parent.mkdir(parents=True,exist_ok=True)
    begin=time.monotonic()
    meta=Reader(ASSET/'atelier.bin',b'JXA1').header()
    bpy.ops.wm.read_factory_settings(use_empty=True)
    sc=bpy.context.scene;sc.name='01 三江东园 · 可编辑'
    world=environment(sc,args.dusk)
    frame_setup(sc,world,30,[])
    still(sc,twilight=1. if args.dusk else 0.)
    scatter=Scatter(sc.collection)
    architecture(sc,scatter,meta)
    vegetation(sc,meta,scatter,args.full_trees)
    groundcover(sc,meta,scatter)
    shared=[g for g in sc.collection.children if not g.name.startswith('15 环境光')]
    fixed_cameras(sc,meta)
    flight(meta,shared)
    if args.rail:rail_scene(args.rail,shared)
    comparison_scenes(shared)
    for current in bpy.data.scenes:
        if current.name.startswith('04 ') or (current==sc and args.dusk):facade_lights(current)
    finishes.atmosphere()
    note=bpy.data.texts.new('先读我 · 东园精细版.txt')
    note.write("""江理漫游　／　江西理工大学三江校区东园　／　非官方外景模型

01 场景含固定视点。选相机，按 Ctrl + 小键盘 0 切换。按小键盘 0 退出相机。
02 场景为 30 fps、12 个镜头的 60 秒航拍。
可选 03 场景是虚构过山车线路，四辆车厢及车头相机可分别调整。
04 场景用 1460∶642 取景，站在东岸看落日和图书馆。05 场景第 1 帧是草坪，第 2 帧是广场。
02、03、05 的场景自定义属性里有季节与灯光关键帧，可调整积雪、枝叶颜色和地面湿润程度。
建筑和绿化跨场景关联，同一网格的修改会同步到其他引用。需要分开改时先生成单用户副本。
11 至 14 集合中每个网格顶点对应一处植栽。进入编辑模式移动点位。
为避免数万对象拖慢视口，样树通过几何节点引用 90 模板库。编辑样株时临时启用该集合。
远景树是否使用完整立体枝叶见 01 的「全三维树冠」属性。用 rebuild.py --full-trees 可启用。
按米建模，图书馆为原点，正 Y 沿校园轴线向北。位置与尺寸包含估算。
使用 V08 的公开派生网格，材质和光照重建。动画含可调的风、雨、落叶与细雪。网页提示与音乐由浏览器负责。
资源来源与署名见 https://github.com/ai-kunkun/jxust-sanjiang-east-3d/blob/main/SOURCES.md
地图数据 © OpenStreetMap contributors，地理数据库依 ODbL 1.0 提供。树木及地表含 Poly Haven CC0 素材。
""")
    sc['全三维树冠']=bool(args.full_trees)
    sc['固定机位']=len(meta['cameras']);sc['乔木点位']=len(meta['trees']);sc['地被点位']=len(meta['cover'])
    screen(sc.camera)
    bpy.context.view_layer.update()
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(output),compress=True,relative_remap=False)
    print('DONE',len(bpy.data.scenes),'scenes',len(bpy.data.objects),'objects',output.stat().st_size,'bytes',round(time.monotonic()-begin,2),'s',flush=True)

if __name__=='__main__':main()
