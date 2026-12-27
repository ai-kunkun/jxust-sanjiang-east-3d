"""Light atmospheric perspective for Cycles and a warm comparison camera."""
import bpy
import numpy as np
from mathutils import Vector
from contextlib import contextmanager

def atmosphere(scene):
    scene.use_nodes=True
    scene.view_layers[0].use_pass_z=True
    tree=scene.node_tree
    tree.nodes.clear()
    layers=tree.nodes.new('CompositorNodeRLayers')
    layers.location=(-610,90)
    curve=tree.nodes.new('CompositorNodeMapRange')
    curve.name='Haze range';curve.location=(-390,-99)
    curve.inputs[1].default_value=320
    curve.inputs[2].default_value=1740
    curve.inputs[4].default_value=.93
    curve.use_clamp=True
    mask=tree.nodes.new('CompositorNodeMath')
    mask.operation='LESS_THAN';mask.location=(-392,-371);mask.inputs[1].default_value=50000.
    mul=tree.nodes.new('CompositorNodeMath')
    mul.operation='MULTIPLY';mul.location=(-128,-123)
    mix=tree.nodes.new('CompositorNodeMixRGB')
    mix.name='Distance haze';mix.location=(82,99)
    mix.inputs[2].default_value=(.566,.796,1.,1.)
    output=tree.nodes.new('CompositorNodeComposite')
    output.location=(332,94)
    tree.links.new(layers.outputs['Depth'],curve.inputs[0])
    tree.links.new(layers.outputs['Depth'],mask.inputs[0])
    tree.links.new(curve.outputs[0],mul.inputs[0])
    tree.links.new(mask.outputs[0],mul.inputs[1])
    tree.links.new(mul.outputs[0],mix.inputs[0])
    tree.links.new(layers.outputs['Image'],mix.inputs[1])
    tree.links.new(mix.outputs[0],output.inputs[0])

@contextmanager
def camera_light(scene,name):
    if name!='dusk':
        curve=scene.node_tree.nodes.get('Haze range')
        if not curve or scene.camera.location.z<300:
            yield
            return
        old=[curve.inputs[i].default_value for i in (1,2,4)]
        for i,v in zip((1,2,4),(810,2620,.79)):curve.inputs[i].default_value=v
        try:yield
        finally:
            for i,v in zip((1,2,4),old):curve.inputs[i].default_value=v
        return
    old_exposure=scene.view_settings.exposure
    scene.view_settings.exposure=.71
    sky=next(n for n in scene.world.node_tree.nodes if n.type=='TEX_ENVIRONMENT')
    oldsky=sky.image
    light=next(o for o in scene.objects if o.type=='LIGHT' and o.data.type=='SUN')
    old_color,energy,rot=tuple(light.data.color),light.data.energy,light.rotation_euler.copy()
    W,H=1536,768
    pitch=np.linspace(np.pi/2,-np.pi/2,H)[:,None]
    azimuth=np.arange(W)[None,:]*(np.pi*2/W)
    img=np.zeros((H,W,4),np.float32)
    fac=np.exp(-np.maximum(0,pitch)*6.)
    glow=np.maximum(0,np.cos(azimuth+.34)*np.cos(pitch-.042))**14
    for i,(zen,hz,strength) in enumerate(zip((.031,.071,.163),(.715,.395,.32),(1.12,.49,.16))):
        img[:,:,i]=((1-fac)*zen+fac*hz+strength*glow)*np.where(pitch<0,.35,1.)
    img[:,:,3]=1
    sunset=bpy.data.images.new('Camera twilight',W,H,float_buffer=True)
    sunset.colorspace_settings.name='Linear Rec.709'
    sunset.pixels.foreach_set(np.flipud(img).ravel());sky.image=sunset
    light.data.energy=.86
    light.data.color=(1,.45,.23)
    light.rotation_euler=Vector((.13,1,-.127)).to_track_quat('-Z','Y').to_euler()
    reset=[]
    for key,warm,weight in [('lamp',(1.,.69,.29),2.4),('fins',(1.,.79,.41),.16),
                            ('pane',(.72,.73,.55),.067),('curtain',(.16,.2,.31),.11),
                            ('lantern',(.73,.92,1.),.96),('litSign',(.7,.91,1.),.97),
                            ('inscription',(1.,.1,.03),.47)]:
        material=bpy.data.materials.get(key)
        if not material:continue
        p=material.node_tree.nodes.get('Principled BSDF')
        col=p.inputs['Emission Color'];gain=p.inputs['Emission Strength']
        reset.append((col,tuple(col.default_value),gain,gain.default_value))
        col.default_value=(*warm,1);gain.default_value=weight
    try:yield
    finally:
        scene.view_settings.exposure=old_exposure
        sky.image=oldsky
        bpy.data.images.remove(sunset)
        light.data.color=old_color;light.data.energy=energy;light.rotation_euler=rot
        for col,c,gain,g in reset:col.default_value=c;gain.default_value=g
