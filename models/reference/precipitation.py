"""World-space rain, snow and wind-borne leaves for the two moving cameras.

Deterministic fields are tiled around the flight path in metre units. Each
particle keeps its own velocity as the camera moves or turns. At a wrap, a
distance falloff has already taken it to zero. No external cache is needed.
"""
import bpy
import numpy as np

def elements(sc, kind, trajectory, collection, obj, animate, material, mesh):
    zone=collection(sc.collection,'21 风物 · '+('航拍' if kind=='flight' else '列车'))
    hidden=collection(sc.collection,'91 风物 · 样本')
    hidden.hide_render=True;hidden.hide_viewport=True
    origin=obj('气象场中心',None,zone)
    origin.empty_display_type='PLAIN_AXES'
    origin.empty_display_size=.18
    animate(origin,'气象中心 · 逐帧',1,'location',trajectory)
    rng=np.random.default_rng(1845)
    if kind=='flight':
        timing={'rain':[(699,0.),(764,.38),(870,.86),(900,.87),(901,0.)],
                'snow':[(1350,0.),(1351,.63),(1520,.94),(1800,.61)],
                'leaf':[(900,0.),(901,.63),(1170,.86),(1350,.75),(1351,0.)]}
    else:
        timing={k:[(1+round(u*sc.frame_end),t) for u,t in keys] for k,keys in {
            'rain':[(.268,0.),(.32,.84),(.39,.84),(.454,0.)],
            'snow':[(.719,0.),(.793,.82),(.874,.95),(.94,.7),(.989,0.)],
            'leaf':[(.47,0.),(.518,.73),(.676,.84),(.754,0.)]}.items()}
    settings={
        # Name, cube width, number, wind vector m/s, radius, half-length, tint, glow.
        'snow':('细雪',39.,18520,(.585,-.420,-1.29),.0108,.0147,(.927,.948,1.),.695),
        'rain':('夏雨',34.,22700,(.86,-1.18,-7.97),.00194,.064,(.675,.777,.838),.34),
        'leaf':('秋叶',38.,587,(1.08,.42,-.984),.035,.064,(.69,.221,.031),.067)}
    for key,(label,span,count,wind,r,h,color,shine) in settings.items():
        mat=material('风物 · '+label,color,.419,.045,shine)
        x,y,z=wind
        v=[(r,0,0), (0,r if key!='leaf' else r*.11,0),(-r,0,0),(0,-r if key!='leaf' else -r*.11,0),
           (x*h/z,y*h/z,h),(-x*h/z,-y*h/z,-h)]
        f=[(a,(a+1)%4,4) for a in range(4)]+[((a+1)%4,a,5) for a in range(4)]
        sample=obj('样本 · '+label,mesh(label,v,f,[mat]),hidden)
        points=bpy.data.meshes.new('分布 · '+label)
        points.vertices.add(count)
        points.vertices.foreach_set('co',rng.uniform(-span/2,span/2,(count,3)).astype('f4').ravel())
        jitter=rng.uniform(.716,1.295,(count,1))
        speed=np.array(wind)[None,:]*jitter
        speed[:,:2]+=rng.normal(0,.263 if key!='rain' else .045,(count,2))
        velocity=points.attributes.new('速度','FLOAT_VECTOR','POINT')
        velocity.data.foreach_set('vector',speed.astype('f4').ravel())
        size=points.attributes.new('粒径','FLOAT','POINT')
        size.data.foreach_set('value',rng.uniform(.46,1.42,count).astype('f4'))
        points.update()
        field=obj(label,points,zone)
        field.parent=origin;field.display_type='BOUNDS'
        field.visible_shadow=False
        field.visible_diffuse=False
        field.visible_glossy=False
        field.visible_transmission=False
        # Rain is already stretched to its exposure length. Disable additional
        # motion vectors so a periodic wrap cannot draw a frame-wide streak.
        for thing in (field,sample):
            if hasattr(thing.cycles,'use_motion_blur'):thing.cycles.use_motion_blur=False
        group=bpy.data.node_groups.new('随风 · '+label,'GeometryNodeTree')
        mod=field.modifiers.new('三维降水与落叶','NODES');mod.node_group=group
        group.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
        group.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
        def node(t,x,y):
            a=group.nodes.new(t);a.location=x,y
            return a
        def bind(socket,value):
            if isinstance(value,(int,float,tuple)):socket.default_value=value
            else:group.links.new(value,socket)
        def math(op,a,b,x,y):
            m=node('ShaderNodeMath',x,y);m.operation=op
            bind(m.inputs[0],a);bind(m.inputs[1],b)
            return m
        def vec(op,a,b,x,y):
            m=node('ShaderNodeVectorMath',x,y);m.operation=op
            bind(m.inputs[0],a)
            if b is not None:bind(m.inputs['Scale' if op=='SCALE' else 1],b)
            return m.outputs['Value' if op=='LENGTH' else 'Vector']
        entry=node('NodeGroupInput',-627,470)
        cam=node('GeometryNodeObjectInfo',-2012,-330)
        cam.inputs['Object'].default_value=origin;cam.transform_space='ORIGINAL'
        clock=node('GeometryNodeInputSceneTime',-2315,-140)
        pos=node('GeometryNodeInputPosition',-1934,203)
        windv=node('GeometryNodeInputNamedAttribute',-2304,82)
        windv.data_type='FLOAT_VECTOR';windv.inputs['Name'].default_value='速度'
        offset=vec('SCALE',windv.outputs['Attribute'],clock.outputs['Seconds'],-2052,36)
        abc=vec('ADD',pos.outputs[0],offset,-1731,70)
        local=vec('SUBTRACT',abc,cam.outputs['Location'],-1526,63)
        uvw=vec('SCALE',local,1./span,-1319,63)
        folded=vec('FRACTION',uvw,None,-1114,63)
        folded=vec('SUBTRACT',folded,(.5,.5,.5),-911,63)
        position=vec('SCALE',folded,span,-702,63)
        placed=node('GeometryNodeSetPosition',119,478)
        bind(placed.inputs[0],entry.outputs[0]);bind(placed.inputs['Position'],position)
        distance=vec('LENGTH',folded,None,-734,-206)
        falloff=math('SUBTRACT',.491,distance,-523,-217)
        fade=math('MULTIPLY',falloff.outputs[0],8.,-318,-223);fade.use_clamp=True
        # A small near clip prevents a flake covering most of the lens.
        near=math('SUBTRACT',distance,.027,-463,-497)
        fade_in=math('MULTIPLY',near.outputs[0],51.,-244,-494);fade_in.use_clamp=True
        weight=math('MULTIPLY',fade.outputs[0],fade_in.outputs[0],-43,-269)
        intensity=node('ShaderNodeValue',-82,-618);intensity.label='强度';intensity.name='强度'
        steps=timing[key]
        for j,(frame,power) in enumerate(steps):
            intensity.outputs[0].default_value=power
            intensity.outputs[0].keyframe_insert('default_value',frame=frame)
            field.hide_render=(power==0 and j==len(steps)-1)
            field.keyframe_insert('hide_render',frame=frame)
        field.hide_render=True;field.keyframe_insert('hide_render',frame=1)
        amount=math('MULTIPLY',weight.outputs[0],intensity.outputs[0],160,-325)
        radius=node('GeometryNodeInputNamedAttribute',90,-847)
        radius.data_type='FLOAT';radius.inputs['Name'].default_value='粒径'
        rad=math('MULTIPLY',amount.outputs[0],radius.outputs['Attribute'],389,-274)
        scale=node('ShaderNodeCombineXYZ',643,-134)
        ref=node('GeometryNodeObjectInfo',502,305)
        ref.inputs['Object'].default_value=sample
        ref.inputs['As Instance'].default_value=True
        inst=node('GeometryNodeInstanceOnPoints',936,357)
        bind(inst.inputs['Points'],placed.outputs[0])
        bind(inst.inputs['Instance'],ref.outputs['Geometry'])
        # Distance is evaluated on the original point stream. Preserve the
        # pre-wrap coordinates across Set Position for the scale field.
        capture=node('GeometryNodeStoreNamedAttribute',-199,516)
        capture.data_type='FLOAT';capture.domain='POINT'
        capture.inputs['Name'].default_value='风物可见度'
        bind(capture.inputs['Geometry'],entry.outputs[0])
        bind(capture.inputs['Value'],rad.outputs[0])
        bind(placed.inputs[0],capture.outputs['Geometry'])
        read=node('GeometryNodeInputNamedAttribute',368,-646)
        read.data_type='FLOAT';read.inputs['Name'].default_value='风物可见度'
        for socket in scale.inputs:bind(socket,read.outputs['Attribute'])
        visible=math('GREATER_THAN',read.outputs['Attribute'],.004,634,-390)
        bind(inst.inputs['Selection'],visible.outputs[0])
        bind(inst.inputs['Scale'],scale.outputs['Vector'])
        if key=='leaf':bind(inst.inputs['Rotation'],offset)
        end=node('NodeGroupOutput',1231,323)
        bind(end.inputs[0],inst.outputs[0])
    sc.frame_set(1)
