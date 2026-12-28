"""Scene-local weather for the editable campus, with no drivers or auto-run code.

Cycles' View Layer attribute reads the active scene's custom property. Shared
meshes can render in summer and in snow without copying geometry or textures.
"""
import bpy
from mathutils import Vector

def attach_weather(mat,*,plant=False,ground=False,snow=True,light=0.,emission=None,wet=False,evening=None):
    nt=mat.node_tree
    bs=nt.nodes.get('Principled BSDF')
    original=bs.inputs['Base Color']
    if original.is_linked:
        base=original.links[0].from_socket
        nt.links.remove(original.links[0])
    else:base=tuple(original.default_value)
    def node(t,x,y):
        n=nt.nodes.new('ShaderNode'+t);n.location=(x,y)
        return n
    def prop(key,x,y):
        n=node('Attribute',x,y);n.attribute_type='VIEW_LAYER';n.attribute_name='east_'+key
        return n.outputs['Fac']
    def connect(dst,v):
        if isinstance(v,(tuple,float,int)):dst.default_value=v
        else:nt.links.new(v,dst)
    def calc(op,x,y,*args):
        n=node('Math',x,y);n.operation=op
        for i,v in enumerate(args):connect(n.inputs[i],v)
        return n.outputs[0]
    def mix(mode,x,y,amount,a,b):
        n=node('MixRGB',x,y);n.blend_type=mode
        for i,v in enumerate((amount,a,b)):connect(n.inputs[i],v)
        return n.outputs[0]
    bs.location=(1200,360);nt.nodes.get('Material Output').location=(1560,360)
    if plant or ground:
        # Multiply the green channel to retain details in both tips and leaves.
        spring=prop('spring',-190,1230);autumn=prop('autumn',50,1230)
        fresh=(1.46,1.18,1.32,1.)
        rust=(3.42,.936,.604,1.) if plant else (1.68,.892,.753,1.)
        base=mix('MULTIPLY',230,850,spring,base,fresh)
        base=mix('MULTIPLY',450,850,autumn,base,rust)
    if evening is not None:
        base=mix('MIX',457,929,prop('twilight',115,899),base,(*evening,1.))
    if snow:
        a=prop('snow',190,-230)
        geom=node('NewGeometry',-80,-638)
        normal=node('SeparateXYZ',150,-650)
        nt.links.new(geom.outputs['Normal'],normal.inputs[0])
        cup=calc('MULTIPLY_ADD',394,-620,normal.outputs[2],.58 if plant else 1.31,.33 if plant else -.24)
        cup.node.use_clamp=True
        coverage=calc('MULTIPLY',624,-246,cup,a)
        base=mix('MIX',856,712,coverage,base,(.79,.853,.935,1.))
    connect(original,base)
    if wet:
        rain=prop('rain',356,-940)
        r=bs.inputs['Roughness'].default_value
        connect(bs.inputs['Roughness'],calc('MULTIPLY_ADD',854,-762,rain,.185-r,r))
    if light>0:
        bs.inputs['Emission Color'].default_value=(*(emission or mat.diffuse_color[:3]),1.)
        dim=bs.inputs['Emission Strength'].default_value
        power=calc('MULTIPLY_ADD',862,-1111,prop('twilight',590,-1111),light-dim,dim)
        connect(bs.inputs['Emission Strength'],power)

def still(sc,*,twilight=0.,autumn=0.,spring=0.,snow=0.,rain=0.):
    for key,f in dict(twilight=twilight,autumn=autumn,spring=spring,snow=snow,rain=rain).items():
        sc['east_'+key]=float(f)
        sc.id_properties_ui('east_'+key).update(min=0.,max=1.,soft_min=0.,soft_max=1.)

def weather_keys(sc,kind):
    """A compact series of editable keys between shot changes or ride sections."""
    layer=next(g for g in sc.collection.children if g.name.startswith('15 环境光'))
    sun=next(o for o in layer.objects if o.type=='LIGHT')
    sun.rotation_mode='QUATERNION'
    sky=sc.world.node_tree.nodes.get('Background').inputs['Strength']
    variants={
        # Spring, rain, autumn, winter snow, twilight, solar power, sky power.
        'spring':(1,0,0,0,0,3.21,.668),
        'summer':(0,0,0,0,0,3.82,.722),
        'rain':(0,.91,0,0,.09,.56,.356),
        'amber':(0,0,.94,0,.16,3.77,.621),
        'fall':(0,0,1,0,.817,2.13,.29),
        'blue':(0,0,.29,.32,1.,.45,.108),
        'winter':(0,0,0,1,.64,1.5,.369),
        'thaw':(.7,0,0,.13,0,2.44,.5),
        'midday':(0,0,0,0,0,3.63,.661)}
    if kind=='proof':
        keys=[(1,'midday'),(2,'amber')]
    elif kind=='flight':
        keys=[(1,'spring'),(450,'spring'),(451,'summer'),(720,'summer'),
              (899,'rain'),(900,'rain'),(901,'amber'),(1200,'amber'),
              (1350,'fall'),(1351,'winter'),(1800,'winter')]
    else:
        keys=[(1+round(t*sc.frame_end),s) for t,s in [(0.,'spring'),(.176,'spring'),(.253,'summer'),
              (.32,'rain'),(.392,'rain'),(.455,'summer'),(.504,'amber'),(.555,'fall'),
              (.689,'fall'),(.788,'blue'),(.839,'winter'),(.938,'winter'),(.984,'thaw'),(1.,'spring')]]
    still(sc)
    for frame,key in keys:
        spring,rain,autumn,snow,twilight,power,strength=variants[key]
        sun.data.energy=power;sky.default_value=strength
        t=max(twilight,.681*autumn)
        direction=Vector((.49*(1.-t)-.8791*t,-.62*(1.-t)+.46616*t,.87*(1.-t)+.11*t))
        col=(1.-.244*snow-.12*rain,.907-.326*t-.066*snow,.767-.511*t+.224*snow+.172*rain)
        sun.data.color=col
        q=(-direction).to_track_quat('-Z','Y')
        if sun.rotation_quaternion.dot(q)<0:q.negate()
        sun.rotation_quaternion=q
        sun.keyframe_insert('rotation_quaternion',frame=frame)
        sun.data.keyframe_insert('color',frame=frame)
        sun.data.keyframe_insert('energy',frame=frame)
        sky.keyframe_insert('default_value',frame=frame)
        if sc.world.node_tree.nodes.get('cloud-cover'):
            overcast=max(1.062*rain,.95*autumn,min(1.,twilight*1.12),.69*snow)
            hour=0. if snow>.5 else max(.727*autumn,twilight)
            for tag,weight in [('hour',hour),('cloud-cover',overcast)]:
                amount=sc.world.node_tree.nodes[tag].outputs[0]
                amount.default_value=weight
                amount.keyframe_insert('default_value',frame=frame)
        for k,value in zip(('spring','rain','autumn','snow','twilight'),(spring,rain,autumn,snow,twilight)):
            sc['east_'+k]=float(value)
            sc.keyframe_insert(data_path='["east_'+k+'"]',frame=frame)
    sc.frame_set(1)
