"""Metre-based exterior finishes and light transport for the editable copy.

Only stock Blender nodes. The same maps and material slots are used in still,
motion and panoramic scenes. No runtime callbacks, cache paths or plugins.
"""
from math import pi, sin, cos
import bpy
import numpy as np
from photo_details import grass_height

def n(t,name,x,y):
    obj=t.nodes.new('ShaderNode'+name)
    obj.location=x,y
    return obj

def plug(t,socket,value):
    if isinstance(value,(int,float,tuple)):
        socket.default_value=value
    else:
        t.links.new(value,socket)

def math(t,op,x,y,*terms,clamp=False):
    f=n(t,'Math',x,y);f.operation=op;f.use_clamp=clamp
    for j,a in enumerate(terms):plug(t,f.inputs[j],a)
    return f.outputs[0]

def tint(t,mode,x,y,amount,a,b):
    m=n(t,'MixRGB',x,y);m.blend_type=mode
    for j,c in enumerate((amount,a,b)):plug(t,m.inputs[j],c)
    return m.outputs[0]

def attr(t,key,x,y):
    a=n(t,'Attribute',x,y);a.attribute_type='VIEW_LAYER';a.attribute_name='east_'+key
    return a.outputs['Fac']

def read(socket):
    return socket.links[0].from_socket if socket.is_linked else tuple(socket.default_value)

def planar(t,vertical=True,x=-1920,y=2310):
    g=n(t,'NewGeometry',x,y)
    if not vertical:return g.outputs['Position']
    e=n(t,'SeparateXYZ',x+185,y)
    plug(t,e.inputs[0],g.outputs['Position'])
    u=math(t,'ADD',x+368,y,e.outputs[0],e.outputs[1])
    v=n(t,'CombineXYZ',x+550,y)
    plug(t,v.inputs[0],u);plug(t,v.inputs[1],e.outputs[2])
    return v.outputs[0]

def noise(t,point,freq,detail,x,y):
    a=n(t,'TexNoise',x,y)
    plug(t,a.inputs['Vector'],point);a.inputs['Scale'].default_value=freq
    a.inputs['Detail'].default_value=detail
    a.inputs['Roughness'].default_value=.62
    return a.outputs['Fac']

def courses(t,uv,wh,seam,x,y,a,b,joint):
    v=n(t,'TexBrick',x,y)
    v.offset=0.; v.offset_frequency=1
    for k,value in {'Vector':uv,'Scale':1.,'Brick Width':wh[0],'Row Height':wh[1],'Mortar Size':seam,
                    'Mortar Smooth':.57,'Color1':(*a,1.),'Color2':(*b,1.),'Mortar':(*joint,1.)}.items():
        plug(t,v.inputs[k],value)
    return v.outputs['Color'],v.outputs['Fac']

def masonry(mat,wall):
    t=mat.node_tree;bs=t.nodes.get('Principled BSDF')
    uv=planar(t,wall)
    dims=(1.42,.868) if wall else (.74,.465)
    grout=(.45,.41,.35) if wall else (.295,.288,.265)
    aligned,joints=courses(t,uv,dims,.007 if wall else .0048,-1060,2340,
                           (.81,.79,.74),(1.18,1.15,1.13),grout)
    base=bs.inputs['Base Color']
    colored=tint(t,'MULTIPLY',-578,2018,.76,read(base),aligned)
    plug(t,base,colored)
    bump=n(t,'Bump',-466,1546)
    bump.invert=True
    bump.inputs['Strength'].default_value=.31
    bump.inputs['Distance'].default_value=.008
    if bs.inputs['Normal'].is_linked:
        plug(t,bump.inputs['Normal'],bs.inputs['Normal'].links[0].from_socket)
    plug(t,bump.inputs['Height'],joints)
    plug(t,bs.inputs['Normal'],bump.outputs['Normal'])

def glass(mat,name):
    t=mat.node_tree;bs=t.nodes.get('Principled BSDF')
    base=bs.inputs['Base Color']
    uv=planar(t)
    # Mottled interior shades remain aligned in world units at distant LOD.
    panels,_=courses(t,uv,(1.586,3.266),.018,-1012,2263,
                     (.55,.65,.73),(1.5,1.48,1.39),(.24,.27,.26))
    plug(t,base,tint(t,'MULTIPLY',-636,2096,.67,read(base),panels))
    if any(key in name for key in ('门拉手','青釉','东门乳','反射幕墙')):return
    # Sparse occupied rooms. Separate glazing panes and dark spandrel strips.
    windows,_=courses(t,uv,(2.87,3.56),.25,-1020,1737,
                      (0.,0.,0.),(1.,1.,1.),(0.,0.,0.))
    pct=math(t,'MULTIPLY_ADD',-744,1700,windows,9.,-6.74,clamp=True)
    intensity=math(t,'MULTIPLY',-456,1644,pct,attr(t,'twilight',-732,1452))
    bs.inputs['Emission Color'].default_value=(.948,.682,.387,1)
    plug(t,bs.inputs['Emission Strength'],math(t,'MULTIPLY',-249,1682,intensity,.72))

def sod(mat):
    """Roughness and two independent scales of yellow/green turf."""
    t=mat.node_tree
    bs=t.nodes.get('Principled BSDF');base=bs.inputs['Base Color']
    uv=planar(t,False)
    big=noise(t,uv,.119,4.,-1630,2355)
    fine=noise(t,uv,3.86,3.5,-1630,1914)
    blades=noise(t,uv,57.,1.,-1630,1463)
    amount=math(t,'MULTIPLY_ADD',-1360,2195,big,1.72,-.73)
    factor=math(t,'MULTIPLY_ADD',-1091,2159,fine,.758,amount,clamp=True)
    grass=tint(t,'MIX',-858,2213,factor,(.058,.119,.017,1),(.337,.398,.049,1))
    detail=math(t,'MULTIPLY_ADD',-1222,1570,blades,1.74,.094)
    blades=tint(t,'MULTIPLY',-586,1982,.69,grass,detail)
    plug(t,base,tint(t,'MIX',-312,1874,.789,read(base),blades))
    bs.inputs['Roughness'].default_value=.89
    bs.inputs['Specular IOR Level'].default_value=.23

def thin_leaves(mat,weight=.265):
    """Some skylight reaches the viewer through backlit leaves."""
    t=mat.node_tree
    bs=t.nodes.get('Principled BSDF')
    base=read(bs.inputs['Base Color'])
    trans=n(t,'BsdfTranslucent',1192,-415)
    plug(t,trans.inputs[0],tint(t,'MULTIPLY',940,-434,1.,base,(1.65,1.45,.856,1.)))
    mix=n(t,'MixShader',1547,286)
    plug(t,mix.inputs[0],weight)
    plug(t,mix.inputs[1],bs.outputs[0]);plug(t,mix.inputs[2],trans.outputs[0])
    t.nodes.get('Material Output').location=(1780,286)
    plug(t,t.nodes.get('Material Output').inputs[0],mix.outputs[0])
    # A low diffuse floor stands in for higher-order interreflection within
    # dense crowns, so that a low bounce budget does not turn them black.
    plug(t,bs.inputs['Emission Color'],base)
    bs.inputs['Emission Strength'].default_value=.103
    bs.inputs['Specular IOR Level'].default_value=.29
    bs.inputs['Roughness'].default_value=.686

def atmosphere():
    """Approximate a thin humid layer on visible rays only.

    Path-length extinction keeps the exterior legible in backlight. Avoid
    costly volume integration in the many thousands of leaf shadow paths.
    """
    t=bpy.data.node_groups.new('赣南 · 远景空气透视','ShaderNodeTree')
    t.interface.new_socket(name='表面',in_out='INPUT',socket_type='NodeSocketShader')
    t.interface.new_socket(name='表面',in_out='OUTPUT',socket_type='NodeSocketShader')
    path=n(t,'LightPath',-1326,836)
    # Reconstruct camera elevation from the incoming ray. Thin the veil
    # above the treetops but keep atmospheric falloff over distant hills.
    g=n(t,'NewGeometry',-2454,1513)
    pos=n(t,'SeparateXYZ',-2196,1574)
    direction=n(t,'SeparateXYZ',-2196,1302)
    plug(t,pos.inputs[0],g.outputs['Position'])
    plug(t,direction.inputs[0],g.outputs['Incoming'])
    height=math(t,'MULTIPLY_ADD',-1776,1490,direction.outputs[2],path.outputs['Ray Length'],pos.outputs[2])
    air=math(t,'MULTIPLY_ADD',-1514,1458,height,-.00253,1.08,clamp=True)
    thickness=math(t,'MULTIPLY_ADD',-1272,1420,air,.74,.26)
    dist=math(t,'MAXIMUM',-1104,574,path.outputs['Ray Length'],52.)
    depth=math(t,'MULTIPLY_ADD',-1004,1014,dist,-.000218,.011336)
    k=math(t,'MULTIPLY',-836,712,depth,thickness)
    factor=math(t,'EXPONENT',-650,588,k)
    veil=math(t,'SUBTRACT',-427,614,1.,factor,clamp=True)
    fac=math(t,'MULTIPLY',-105,692,veil,path.outputs['Is Camera Ray'])
    fall=attr(t,'autumn',-1326,141)
    warm=tint(t,'MIX',-1017,147,fall,(.506,.649,.765,1),(.989,.794,.611,1))
    blue=attr(t,'twilight',-994,-139)
    color=tint(t,'MIX',-622,121,blue,warm,(.194,.221,.268,1))
    emit=n(t,'Emission',-146,217)
    plug(t,emit.inputs['Color'],color)
    entry=t.nodes.new('NodeGroupInput');entry.location=(-90,434)
    exit_node=t.nodes.new('NodeGroupOutput');exit_node.location=(497,521)
    mix=n(t,'MixShader',255,518)
    plug(t,mix.inputs[0],fac);plug(t,mix.inputs[1],entry.outputs[0]);plug(t,mix.inputs[2],emit.outputs[0])
    plug(t,exit_node.inputs[0],mix.outputs[0])
    for m in bpy.data.materials:
        tree=m.node_tree
        if not tree:continue
        out=tree.nodes.get('Material Output')
        if not out or not out.inputs[0].is_linked:continue
        front=n(tree,'Group',out.location.x,out.location.y)
        front.node_tree=t;front.width=195
        out.location.x+=260
        plug(tree,front.inputs[0],out.inputs[0].links[0].from_socket)
        plug(tree,out.inputs[0],front.outputs[0])


def turf(scatter,collection,leaf,mesh):
    """Root individual bent grass blades on the 58 by 58 lawn grid.

    This local high-density patch is instance-only. It adds no download to
    WebGL. Match the real sloped surface, with slightly buried brown roots.
    """
    rng=np.random.default_rng(712643)
    for index in range(3):
        pts=[];scale=[];rotation=[]
        for x,z in rng.uniform((183.,100.),(233.,156.),size=(23200,2)):
            y=grass_height(x,z)
            if y<.015:continue
            s=rng.uniform(.78,1.22)
            height=s*(1.+.19*sin(1.84*x)*cos(.38*z)+.18*cos(.7*z))
            pts.append((x,-z,.079+y))
            scale.append((s,s,height))
            rotation.append((0.,0.,rng.uniform(0,pi*2)))
        v=[];f=[];rgb=[]
        for j in range(65):
            a=pi*(.763934*j+index*.21)
            r=.225*np.sqrt(rng.random())
            h=rng.uniform(.03,.081)
            origin=np.array([r*cos(a),r*sin(a),-.004])
            b=a+rng.uniform(-1.63,1.63)
            wide=rng.uniform(.0017,.0045)*np.array([-sin(b),cos(b),0.])
            lean=np.array([cos(b),sin(b),0.])*rng.uniform(.14,.96)
            bent=origin+h*(np.array([0.,0.,.686])+lean*.29)
            tip=origin+h*(np.array([0.,0.,1.])+lean)
            i=len(v)
            v.extend([origin-wide,origin+wide,bent+wide*.716,bent-wide*.716,tip])
            f.extend([(i,i+1,i+2),(i,i+2,i+3),(i+3,i+2,i+4)])
            c=np.array([[.161,.246,.019],[.257,.362,.049],[.213,.311,.034]])[index]*rng.uniform(.61,1.36)
            rgb.extend((c*.34,c*.49,c*.87,c*1.03,c*1.42))
        name='东草坪 · 短草 %d'%(index+1)
        g=mesh(name,v,f,[leaf],colors=rgb)
        scatter.add(collection,name,g,pts,scale,rotation,as_bounds=True)
        print('Turf',index+1,len(pts),'tufts',flush=True)


def skylight(t,bg,direction,elevation,dusk):
    """High, optically thin cloud streaks. Keyframe the sky independently of exposure."""
    uv=n(t,'VectorMath',-958,1340);uv.operation='MULTIPLY'
    plug(t,uv.inputs[0],direction)
    uv.inputs[1].default_value=(2.5,2.68,18.42)
    cloud=noise(t,uv.outputs[0],2.06,4.64,-710,1368)
    streak=math(t,'MULTIPLY_ADD',-461,1404,cloud,2.76,-1.103,clamp=True)
    fade=math(t,'MULTIPLY_ADD',-458,1175,elevation,-1.34,.803,clamp=True)
    wisps=math(t,'MULTIPLY',-172,1123,fade,streak)
    time=n(t,'Value',-315,1903)
    time.name='hour';time.label='暮色'
    time.outputs[0].default_value=1. if dusk else 0.
    # A second layer covers the cumulus during an overcast spell and at
    # sundown. Add warm scattered light towards the same west-facing horizon.
    sun=n(t,'VectorMath',-173,2054);sun.operation='DOT_PRODUCT'
    plug(t,sun.inputs[0],direction)
    sun.inputs[1].default_value=(-.8791,.46616,.09905)
    dot=math(t,'MAXIMUM',78,2054,sun.outputs['Value'],0.)
    glow=math(t,'POWER',287,2042,dot,11.)
    high=tint(t,'MIX',97,1077,wisps,(1.,.956,.919,1),(.609,.64,.683,1))
    weight=math(t,'MULTIPLY',107,1741,time.outputs[0],glow)
    warm=tint(t,'ADD',460,1694,weight,high,(.52,.258,.119,1))
    if dusk:
        f=math(t,'MULTIPLY',431,1161,wisps,.61)
        tones=tint(t,'MULTIPLY',689,694,f,bg,warm)
        tones=tint(t,'ADD',902,689,glow,tones,(.24,.066,.008,1))
    else:
        weather=n(t,'Value',63,867)
        weather.name='cloud-cover';weather.label='遮云'
        weather.outputs[0].default_value=0.
        e=math(t,'MULTIPLY_ADD',226,1354,elevation,1.99,0.,clamp=True)
        ceiling=tint(t,'MIX',502,1421,e,warm,(.31,.506,.761,1))
        tones=tint(t,'MIX',760,635,weather.outputs[0],bg,ceiling)
        tones=tint(t,'ADD',965,678,weight,tones,(2.7,1.26,.49,1))
    path=n(t,'LightPath',814,-478)
    energy=tint(t,'MULTIPLY',1478,164,path.outputs['Is Diffuse Ray'],tones,
                (1.31,1.29,1.27,1.) if dusk else (1.58,1.51,1.465,1.))
    return energy


def planting_bed(k,rng):
    """Low woody stems, arched blades and small compound leaves, in unit space."""
    v=[];f=[];tint=[]
    def triangle_strip(p,mid,tip,a,b,rgb):
        i=len(v)
        v.extend((p,mid+a,tip,mid-a,mid+b))
        f.extend(((i,i+1,i+4),(i+1,i+2,i+4),(i+2,i+3,i+4),(i+3,i,i+4)))
        tint.extend((rgb*.31,rgb*.72,rgb*1.27,rgb*.87,rgb))
    def stem(p,q,w,clr):
        i=len(v)
        for dx,dy in ((1.,0.),(-.5,.866),(-.5,-.866)):
            axis=np.array((dx*w,dy*w,0))
            v.extend((p+axis,q+axis*.26))
            tint.extend((clr*.48,clr))
        for j in range(3):
            a=i+j*2;b=i+((j+1)%3)*2
            f.extend(((a,b,a+1),(a+1,b,b+1)))
    if k in (2,3):
        for j in range(173 if k==2 else 119):
            angle=2.39996*j;pos=np.sqrt(rng.random())*.395
            dx,dy=cos(angle),sin(angle)
            h=(.97-2.13*pos*pos)*rng.uniform(.46,1.15)
            origin=np.array([dx*pos*.672,dy*pos*.672,-.046])
            tip=origin+np.array([dx,dy,0])*(pos+.04)*.682+np.array([0,0,h])
            mid=origin*.663+tip*.337+np.array([0.,0.,h*.381])
            a=np.array([-.016*dy,.016*dx,.007])
            color=np.array([.152,.243,.025])*rng.uniform(.491,1.345)
            triangle_strip(origin,mid,tip,a,np.array([dx,dy,0])*.012,color)
    else:
        for j in range(195):
            angle=2.39996*j
            pos=np.sqrt(rng.random())*.481
            dx,dy=cos(angle),sin(angle)
            h=(.916-pos*pos*1.96)*rng.uniform(.673,1.053)
            if k==1:h=rng.uniform(.672,.971)
            root=np.array([dx*pos*.282,dy*pos*.282,-.024])
            head=np.array([dx*pos,dy*pos,h])
            stem(root,head,.0091,np.array([.083,.051,.013]))
            for q in range(9):
                # Lower leaves fill the base and overlap with neighbouring plants.
                a=angle+q*2.401
                x,y=cos(a),sin(a)
                t=.153+q*.1003
                base=root*(1.-t)+head*t
                length=rng.uniform(.061,.124)
                lift=rng.uniform(.026,.149)*(.57+t*.48)
                tip=base+np.array([x*length,y*length,lift])
                mid=base*.442+tip*.558+np.array([0,0,.024])
                spread=np.array([-y,x,rng.uniform(-.41,.41)])*rng.uniform(.019,.038)
                c=np.array([.125,.212,.027])*(.33+.74*t)*rng.uniform(.62,1.43)
                if k==4 and q>=7 and j%3!=0:c=np.array([.599,.058,.121])*rng.uniform(.62,1.36)
                triangle_strip(base,mid,tip,spread,np.array([0.,0.,.014]),c)
    return v,f,tint

def mineral(mat):
    t=mat.node_tree
    bs=t.nodes.get('Principled BSDF')
    uv=planar(t,False)
    patches=noise(t,uv,5.45,5.,-1446,2315)
    speck=noise(t,uv,68.61,3.,-1425,1839)
    stain=math(t,'MULTIPLY_ADD',-1168,2210,patches,1.52,-.38)
    tone=math(t,'MULTIPLY_ADD',-954,2185,speck,1.,stain)
    base=bs.inputs['Base Color']
    plug(t,base,tint(t,'MULTIPLY',-711,1889,.91,read(base),tone))
    bump=n(t,'Bump',-655,1493)
    bump.inputs['Strength'].default_value=.365
    bump.inputs['Distance'].default_value=.0078
    plug(t,bump.inputs['Height'],speck);plug(t,bs.inputs['Normal'],bump.outputs[0])
